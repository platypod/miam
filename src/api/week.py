"""The week's plan, the shopping list and the stock, kept the same on every phone.

Phones change things while offline, so changes arrive as a list, maybe late, maybe twice.
Each one has an id and is applied once. Each touches one thing only (a tick does not carry
the name), so a tick and an edit of the same item both survive. One that no longer makes
sense is refused alone: it must never block those behind it.
"""

from collections.abc import Iterable
from datetime import date, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

import asyncpg
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints, TypeAdapter, ValidationError

import habits
import hours
import ingredients
import live
import shopping
from api.deps import CurrentHousehold, Household

router = APIRouter(prefix="/api/h/{household_id}")

PAST_DAYS = 60
MAX_ITEMS = 1000
USUAL = 100  # suggested, on the phone
MAX_USUAL = 500  # remembered
LEFTOVER_DAYS = 3  # sante.fr: home-made leftovers, in the fridge
FREEZER_DAYS = 90

Meal = Literal["lunch", "dinner"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Words = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Servings = Annotated[int, Field(ge=1, le=1000)]


class Change(BaseModel):
    id: UUID


class ItemAdd(Change):
    type: Literal["item.add"]
    item: UUID
    name: Words


class ItemTick(Change):
    type: Literal["item.tick"]
    item: UUID
    done: bool


class ItemName(Change):
    type: Literal["item.name"]
    item: UUID
    name: Words


class ItemDelete(Change):
    type: Literal["item.delete"]
    item: UUID


class ItemClear(Change):
    type: Literal["item.clear"]
    items: Annotated[list[UUID], Field(max_length=MAX_ITEMS)]


class UsualForget(Change):
    type: Literal["usual.forget"]
    key: Words


class PlanAdd(Change):
    type: Literal["plan.add"]
    entry: UUID
    day: date
    meal: Meal
    kind: Literal["recipe", "leftover", "place", "text"]
    recipe_id: UUID | None = None
    place_id: UUID | None = None
    title: Title | None = None
    servings: Servings | None = None
    stock: UUID | None = None


class PlanEdit(Change):
    type: Literal["plan.edit"]
    entry: UUID
    day: date
    meal: Meal
    title: Title | None = None
    servings: Servings | None = None


class PlanDelete(Change):
    type: Literal["plan.delete"]
    entry: UUID


class PlanCooked(Change):
    type: Literal["plan.cooked"]
    entry: UUID
    cooked: bool


class StockFields(Change):
    stock: UUID
    place: Literal["fridge", "freezer", "pantry"] | None = None
    quantity: Annotated[float, Field(gt=0, le=1_000_000, allow_inf_nan=False)] | None = None
    unit: str | None = None
    expires_on: date | None = None
    estimated: bool = True
    thawed: bool = False
    portions: Servings | None = None


class StockAdd(StockFields):
    type: Literal["stock.add"]
    name: Words
    leftover: bool = False
    recipe_id: UUID | None = None


class StockSet(StockFields):
    """Only what is sent changes, so that two edits of different things both survive."""
    type: Literal["stock.set"]
    name: Words | None = None


class StockRemove(Change):
    type: Literal["stock.remove"]
    stock: UUID


ANY_CHANGE = TypeAdapter(Annotated[
    ItemAdd | ItemTick | ItemName | ItemDelete | ItemClear | UsualForget | PlanAdd | PlanEdit | PlanDelete
    | PlanCooked | StockAdd | StockSet | StockRemove,
    Field(discriminator="type"),
])


class Refused(Exception):
    pass


async def _lock(conn: asyncpg.Connection, household: Household) -> None:
    """One change at a time per household, so that merging sees what the other just added."""
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", str(household.id))


# ------------------------------------------------------------------- state


def _with_closed(entry: asyncpg.Record) -> dict:
    out = dict(entry)
    closed, announced, _ = out.pop("closed_days"), out.pop("announced"), out.pop("site")
    out["closed"] = hours.covers(entry["day"], closed)
    out["announced"] = not out["closed"] and hours.covers(entry["day"], announced)
    out["maybe_closed"] = [] if out["closed"] or out["announced"] else habits.maybe(closed, entry["day"])
    return out


async def _state(conn: asyncpg.Connection, household: Household) -> dict:
    # Row-level security hides a recipe that is no longer shared with us: only its title stays.
    entries = await conn.fetch(
        "SELECT e.id, e.day, e.meal, e.kind, r.id AS recipe_id, p.id AS place_id, "
        "       coalesce(r.title, p.name, e.title) AS title, coalesce(e.servings, r.servings) AS servings, "
        "       r.servings IS NOT NULL AS scalable, e.listed, e.cooked, e.stock_id, " + hours.WANTED_PLACE + " "
        "FROM plan_entry e LEFT JOIN recipe r ON r.id = e.recipe_id LEFT JOIN place p ON p.id = e.place_id "
        "WHERE e.household_id = $1 AND e.day >= current_date - $2::int ORDER BY e.day, e.created_at, e.id",
        household.id, PAST_DAYS,
    )
    items = await conn.fetch(
        "SELECT id, name, food, aisle, done FROM shopping_item WHERE household_id = $1 ORDER BY created_at, id",
        household.id,
    )
    needs: dict[UUID, list[asyncpg.Record]] = {}
    for n in await conn.fetch(
        "SELECT n.item_id, n.quantity, n.unit, coalesce(r.title, e.title) AS title "
        "FROM shopping_need n JOIN plan_entry e ON e.household_id = n.household_id AND e.id = n.entry_id "
        "LEFT JOIN recipe r ON r.id = e.recipe_id WHERE n.household_id = $1 ORDER BY e.day, e.id",
        household.id,
    ):
        needs.setdefault(n["item_id"], []).append(n)
    stock = await conn.fetch(
        "SELECT s.id, s.name, s.food, s.place, s.quantity, s.unit, s.expires_on, s.estimated, s.thawed, s.leftover, "
        "       r.id AS recipe_id, s.portions "
        "FROM stock_item s LEFT JOIN recipe r ON r.id = s.recipe_id "
        "WHERE s.household_id = $1 ORDER BY s.expires_on NULLS LAST, s.created_at, s.id", household.id)
    # Bought often, and lately: once last week is worth as much as four times a season ago.
    usual = await conn.fetch(
        "SELECT key, name, food FROM usual_item WHERE household_id = $1 "
        "ORDER BY times / (1 + extract(epoch FROM now() - last_at) / 2592000) DESC, key LIMIT $2", household.id, USUAL)
    return {
        "usual": [dict(u) for u in usual],
        "stock": [dict(s) for s in stock],
        "entries": [_with_closed(e) for e in entries],
        "items": [
            {**dict(i),
             "amounts": shopping.total((n["quantity"], n["unit"]) for n in needs.get(i["id"], ())),
             "meals": list(dict.fromkeys(n["title"] for n in needs.get(i["id"], ())))}
            for i in items
        ],
    }


@router.get("/week")
async def get_week(household: CurrentHousehold):
    """The plan, from two months ago, and the shopping list: what a phone keeps for offline use."""
    async with household.tx() as conn:
        return await _state(conn, household)


@router.get("/week/events")
async def events(household: CurrentHousehold):
    return StreamingResponse(live.stream(household.id), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


# ----------------------------------------------------------------- changes


async def _drop_unneeded(conn: asyncpg.Connection, household: Household, items: Iterable[UUID]) -> None:
    """Forget what only a removed meal needed, unless it is bought already."""
    await conn.execute(
        "DELETE FROM shopping_item i WHERE household_id = $1 AND id = ANY($2::uuid[]) AND NOT done AND NOT manual "
        "AND NOT EXISTS (SELECT 1 FROM shopping_need n WHERE n.household_id = i.household_id AND n.item_id = i.id)",
        household.id, list(items),
    )


async def _corrections(conn: asyncpg.Connection, household: Household) -> dict[str, str]:
    return {r["phrase"]: r["food"] for r in await conn.fetch(
        "SELECT phrase, food FROM food_correction WHERE household_id = $1", household.id)}


async def _remember(conn: asyncpg.Connection, household: Household, name: str, food: str | None, again: bool = True) -> None:
    """What people buy, to suggest it next time. "12 œufs" and "6 œufs" are one thing: the last words stay."""
    known = ingredients.foods().get(food)
    key = ingredients.phrase_key(ingredients.read(name).phrase if name else known.fr if known else "") or name.lower()
    if not key:
        return
    await conn.execute(
        "INSERT INTO usual_item AS u (household_id, key, name, food) VALUES ($1, $2, $3, $4) ON CONFLICT (household_id, key) "
        "DO UPDATE SET name = coalesce(nullif(excluded.name, ''), u.name), food = excluded.food, times = u.times + $5, last_at = now()",
        household.id, key, name, food, int(again))
    await conn.execute(
        "DELETE FROM usual_item WHERE household_id = $1 AND key IN "
        "(SELECT key FROM usual_item WHERE household_id = $1 ORDER BY last_at DESC, key OFFSET $2)", household.id, MAX_USUAL)


async def _bought(conn: asyncpg.Connection, household: Household, item: asyncpg.Record) -> None:
    """A ticked item reaches the stock, if it is a food we know."""
    food = item["food"]
    if food not in ingredients.foods() or food in shopping.NOT_BOUGHT:
        return
    place, days = ingredients.keeping(food)
    # A new packet of flour is not worth a second line. We no longer know how much there is.
    if days is None and await conn.fetchval(
        "UPDATE stock_item SET quantity = NULL, unit = NULL WHERE household_id = $1 AND food = $2 "
        "AND place = 'pantry' AND expires_on IS NULL RETURNING true", household.id, food,
    ):
        return
    # The amount the plan needs is not what people buy. The amount they wrote is.
    line = ingredients.read(item["name"]) if item["name"] else None
    quantity = line.quantity_max or line.quantity if line and line.food == food else None
    await conn.execute(
        "INSERT INTO stock_item (household_id, id, name, food, place, quantity, unit, expires_on) "
        "VALUES ($1, $2, '', $3, $4, $5, $6, current_date + $7::int) ON CONFLICT (household_id, id) DO NOTHING",
        household.id, item["id"], food, place, quantity, line.unit if quantity else None, days)


async def _apply(conn: asyncpg.Connection, household: Household, c: Any) -> None:
    h = household.id
    match c:
        case ItemAdd():
            if await conn.fetchval("SELECT count(*) FROM shopping_item WHERE household_id = $1", h) >= MAX_ITEMS:
                raise Refused
            food = ingredients.read(c.name, await _corrections(conn, household)).food
            added = await conn.fetchval(
                "INSERT INTO shopping_item (household_id, id, name, food, aisle, manual) "
                "VALUES ($1, $2, $3, $4, $5, true) ON CONFLICT (household_id, id) DO NOTHING RETURNING true",
                h, c.item, c.name, food, ingredients.foods()[food].aisle if food else "other",
            )
            if added:
                await _remember(conn, household, c.name, food)
        case ItemTick():
            item = await conn.fetchrow(
                "UPDATE shopping_item SET done = $3 WHERE household_id = $1 AND id = $2 AND done <> $3 "
                "RETURNING id, name, food, manual", h, c.item, c.done)
            if item and c.done:
                await _remember(conn, household, item["name"], item["food"], again=not item["manual"])
                await _bought(conn, household, item)
            elif item:
                await conn.execute("DELETE FROM stock_item WHERE household_id = $1 AND id = $2", h, c.item)
        case ItemName():
            food = ingredients.read(c.name, await _corrections(conn, household)).food
            await conn.execute(
                "UPDATE shopping_item SET name = $3, food = $4, aisle = $5, manual = true "
                "WHERE household_id = $1 AND id = $2",
                h, c.item, c.name, food, ingredients.foods()[food].aisle if food else "other",
            )
        case UsualForget():
            await conn.execute("DELETE FROM usual_item WHERE household_id = $1 AND key = $2", h, c.key)
        case ItemDelete():
            await conn.execute("DELETE FROM shopping_item WHERE household_id = $1 AND id = $2", h, c.item)
        case ItemClear():
            # Only what is still ticked: someone may have put an item back meanwhile.
            await conn.execute(
                "DELETE FROM shopping_item WHERE household_id = $1 AND id = ANY($2::uuid[]) AND done", h, c.items)
        case PlanAdd():
            title, recipe, place = c.title, None, None
            stock = await conn.fetchval(
                "SELECT id FROM stock_item WHERE household_id = $1 AND id = $2 AND leftover", h, c.stock)
            if c.kind in ("recipe", "leftover") and c.recipe_id:
                recipe, title = c.recipe_id, await conn.fetchval("SELECT title FROM recipe WHERE id = $1", c.recipe_id)
            elif c.kind == "place" and c.place_id:
                place, title = c.place_id, await conn.fetchval("SELECT name FROM place WHERE id = $1", c.place_id)
            if not title or (c.kind == "recipe" and not recipe) or (c.kind == "place" and not place):
                raise Refused
            await conn.execute(
                "INSERT INTO plan_entry (household_id, id, day, meal, kind, recipe_id, place_id, title, servings, stock_id) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) ON CONFLICT (household_id, id) DO NOTHING",
                h, c.entry, c.day, c.meal, c.kind, recipe, place, title, c.servings, stock,
            )
        case PlanEdit():
            old = await conn.fetchrow(
                "SELECT e.listed, coalesce(e.servings, r.servings) AS servings FROM plan_entry e "
                "LEFT JOIN recipe r ON r.id = e.recipe_id WHERE e.household_id = $1 AND e.id = $2", h, c.entry)
            if not old:
                return
            await conn.execute(
                "UPDATE plan_entry SET day = $3, meal = $4, servings = coalesce($5, servings), "
                "title = CASE WHEN recipe_id IS NULL AND place_id IS NULL THEN coalesce($6, title) ELSE title END "
                "WHERE household_id = $1 AND id = $2",
                h, c.entry, c.day, c.meal, c.servings, c.title,
            )
            # The list follows, except for what is bought already.
            if old["listed"] and old["servings"] and c.servings and c.servings != old["servings"]:
                await conn.execute(
                    "UPDATE shopping_need n SET quantity = quantity * $3 FROM shopping_item i "
                    "WHERE n.household_id = $1 AND n.entry_id = $2 AND i.household_id = n.household_id "
                    "AND i.id = n.item_id AND NOT i.done",
                    h, c.entry, c.servings / old["servings"],
                )
        case PlanDelete():
            items = [r["item_id"] for r in await conn.fetch(
                "DELETE FROM shopping_need WHERE household_id = $1 AND entry_id = $2 RETURNING item_id", h, c.entry)]
            await conn.execute("DELETE FROM plan_entry WHERE household_id = $1 AND id = $2", h, c.entry)
            await _drop_unneeded(conn, household, items)
        case PlanCooked():
            await conn.execute(
                "UPDATE plan_entry SET cooked = $3 WHERE household_id = $1 AND id = $2", h, c.entry, c.cooked)
        case StockAdd():
            if (c.unit and c.unit not in ingredients.UNITS) or await conn.fetchval(
                    "SELECT count(*) FROM stock_item WHERE household_id = $1", h) >= MAX_ITEMS:
                raise Refused
            line = ingredients.read(c.name, await _corrections(conn, household))
            food = None if c.leftover else line.food
            place, days = ("fridge", LEFTOVER_DAYS) if c.leftover else ingredients.keeping(food)
            if c.place and c.place != place:
                place, days = c.place, FREEZER_DAYS if c.place == "freezer" else days
            quantity, unit = (c.quantity, c.unit) if c.quantity or c.leftover else (line.quantity, line.unit)
            recipe = await conn.fetchval("SELECT id FROM recipe WHERE id = $1", c.recipe_id)
            await conn.execute(
                "INSERT INTO stock_item (household_id, id, name, food, place, quantity, unit, expires_on, estimated, "
                "thawed, leftover, recipe_id, portions) VALUES ($1, $2, $3, $4, $5, $6, $7, "
                "coalesce($8, current_date + $9::int), $10, $11, $12, $13, $14) ON CONFLICT (household_id, id) DO NOTHING",
                # A plain "2 kg de pommes" is an amount and a food: no need to keep the words.
                h, c.stock, "" if food and line.status == "read" and line.quantity else c.name, food, place, quantity,
                unit if quantity else None, c.expires_on, None if "expires_on" in c.model_fields_set else days,
                c.estimated or not c.expires_on, c.thawed, c.leftover, recipe, c.portions,
            )
        case StockSet():
            if c.unit and c.unit not in ingredients.UNITS:
                raise Refused
            values = {f: getattr(c, f) for f in ("place", "quantity", "unit", "expires_on", "estimated", "thawed",
                                                 "portions", "name") if f in c.model_fields_set}
            if any(values.get(f, "") is None for f in ("place", "name")):
                raise Refused
            if c.name:
                values["food"] = ingredients.read(c.name, await _corrections(conn, household)).food
            if values:  # the names come from the list above, never from the request
                await conn.execute(
                    f"UPDATE stock_item SET {', '.join(f'{f} = ${n}' for n, f in enumerate(values, 3))} "
                    "WHERE household_id = $1 AND id = $2", h, c.stock, *values.values())
        case StockRemove():
            await conn.execute("DELETE FROM stock_item WHERE household_id = $1 AND id = $2", h, c.stock)


class SyncBody(BaseModel):
    # Read one by one below, so that a bad change is refused alone.
    changes: Annotated[list[dict[str, Any]], Field(max_length=200)]


@router.post("/week/sync")
async def sync(body: SyncBody, household: CurrentHousehold):
    refused = []
    async with household.tx() as conn:
        await _lock(conn, household)
        for raw in body.changes:
            try:
                change = ANY_CHANGE.validate_python(raw)
                if not await conn.fetchval(
                    "INSERT INTO applied_change (household_id, id) VALUES ($1, $2) "
                    "ON CONFLICT DO NOTHING RETURNING true", household.id, change.id,
                ):
                    continue
                async with conn.transaction():
                    await _apply(conn, household, change)
            except (ValidationError, Refused, asyncpg.IntegrityConstraintViolationError, asyncpg.DataError):
                refused.append(raw.get("id"))
        await conn.execute(
            "DELETE FROM applied_change WHERE household_id = $1 AND applied_at < now() - interval '90 days'",
            household.id)
        state = await _state(conn, household)
    if body.changes:
        live.changed(household.id)
    return {**state, "refused": refused}


# ------------------------------------------------------ from plan to list


async def _needs(conn: asyncpg.Connection, household: Household, where: str, *args) -> tuple[list, list[shopping.Need]]:
    entries = await conn.fetch(
        "SELECT e.id, e.day, r.id AS recipe_id, r.title, coalesce(e.servings, r.servings)::float / r.servings AS factor "
        "FROM plan_entry e JOIN recipe r ON r.id = e.recipe_id "
        f"WHERE e.household_id = $1 AND e.kind = 'recipe' AND NOT e.listed AND NOT e.cooked AND {where} ORDER BY e.day, e.created_at",
        household.id, *args,
    )
    lines: dict[UUID, list] = {}
    for line in await conn.fetch(
        "SELECT recipe_id, raw, status, quantity, quantity_max, unit, food FROM ingredient "
        "WHERE recipe_id = ANY($1::uuid[]) ORDER BY recipe_id, position", [e["recipe_id"] for e in entries],
    ):
        lines.setdefault(line["recipe_id"], []).append(line)
    return entries, shopping.collect((e["id"], e["factor"] or 1, lines.get(e["recipe_id"], [])) for e in entries)


@router.get("/week/needs")
async def preview_needs(start: date, household: CurrentHousehold, until: date | None = None):
    """What the planned recipes need and the list does not have yet."""
    async with household.tx() as conn:
        entries, needs = await _needs(
            conn, household, "e.day BETWEEN $2 AND $3", start, until or start + timedelta(days=6))
        stock: dict[str, list] = {}
        for s in await conn.fetch(
                "SELECT food, quantity, unit FROM stock_item WHERE household_id = $1 AND food IS NOT NULL", household.id):
            stock.setdefault(s["food"], []).append((s["quantity"], s["unit"]))
    titles = {e["id"]: e["title"] for e in entries}
    covered = {entry for need in needs for entry, *_ in need.parts}
    return {
        "entries": list(titles),
        # Planned, but nothing to buy is written in the recipe.
        "empty": [title for entry, title in titles.items() if entry not in covered],
        "needs": [
            {"key": n.key, "name": n.name, "food": n.food, "aisle": n.aisle, "staple": n.staple,
             "have": shopping.enough(stock.get(n.food, []), ((q, u) for _, q, u in n.parts)),
             "amounts": shopping.total((q, u) for _, q, u in n.parts),
             "meals": list(dict.fromkeys(titles[e] for e, *_ in n.parts))}
            for n in needs
        ],
    }


class NeedsBody(BaseModel):
    # What the person saw and confirmed, not whatever is planned by now.
    entries: Annotated[list[UUID], Field(max_length=200)]
    skip: Annotated[list[str], Field(max_length=5000)] = []


@router.post("/week/needs")
async def add_needs(body: NeedsBody, household: CurrentHousehold):
    async with household.tx() as conn:
        await _lock(conn, household)
        entries, needs = await _needs(conn, household, "e.id = ANY($2::uuid[])", body.entries)
        await conn.execute(
            "UPDATE plan_entry SET listed = true WHERE household_id = $1 AND id = ANY($2::uuid[])",
            household.id, [e["id"] for e in entries])
        # Joins what is still to buy. Something already in the basket needs a new line.
        waiting = {r["food"] or "=" + r["name"].lower(): r["id"] for r in await conn.fetch(
            "SELECT id, food, name FROM shopping_item WHERE household_id = $1 AND NOT done", household.id)}
        skip = set(body.skip)
        for need in needs:
            if need.key in skip:
                continue
            item = waiting.get(need.key)
            if not item:
                item = uuid4()
                await conn.execute(
                    "INSERT INTO shopping_item (household_id, id, name, food, aisle, manual) "
                    "VALUES ($1, $2, $3, $4, $5, false)",
                    household.id, item, need.name, need.food, need.aisle)
            await conn.executemany(
                "INSERT INTO shopping_need (household_id, item_id, entry_id, quantity, unit) VALUES ($1, $2, $3, $4, $5)",
                [(household.id, item, *part) for part in need.parts])
        state = await _state(conn, household)
    live.changed(household.id)
    return state
