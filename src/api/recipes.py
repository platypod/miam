"""Recipes: writing, importing, correcting what the app read, and sharing."""

from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints
from starlette.concurrency import run_in_threadpool

import importer
import ingredients
import nutrition
import photos
import seasons
from api import sharing
from api.deps import CurrentAccount, CurrentHousehold, Household, error
from fetch import FetchError, fetch_image, fetch_page
from security import RateLimit

router = APIRouter(prefix="/api/h/{household_id}/recipes")
food_router = APIRouter(prefix="/api/foods")
# Each import makes the server download a page: enough for a cooking binge, not for abuse.
import_limit = RateLimit(limit=60, window=60 * 60)

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Url = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[hH][tT][tT][pP][sS]?://\S+$", max_length=2000)
]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=40)]
RawLine = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Step = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
Minutes = Annotated[int, Field(ge=0, le=100_000)]


class RecipeBody(BaseModel):
    title: Title
    notes: Annotated[str, Field(max_length=20000)] = ""
    source_url: Url | None = None
    servings: Annotated[int, Field(ge=1, le=1000)] | None = None
    prep_minutes: Minutes | None = None
    cook_minutes: Minutes | None = None
    tags: Annotated[list[Tag], Field(max_length=20)] = []
    steps: Annotated[list[Step], Field(max_length=100)] = []
    ingredients: Annotated[list[RawLine], Field(max_length=200)] = []
    photo_id: UUID | None = None


@food_router.get("")
async def list_foods(_: CurrentAccount):
    """The foods the app knows. Common to everyone."""
    return [{"id": f.id, "fr": f.fr, "en": f.en, "aisle": f.aisle, "days": ingredients.keeping(f.id)[1],
             "months": sorted(seasons.months().get(f.id, ())) or None}
            for f in ingredients.foods().values()]


# `shared_by` is null for our own recipes, and names the household otherwise.
SELECT = """
    SELECT r.id, r.title, r.source_url, r.servings, r.prep_minutes, r.cook_minutes, r.tags, r.photo_id,
           CASE WHEN r.household_id <> $1 THEN h.name END AS shared_by {more}
    FROM recipe r LEFT JOIN household h ON h.id = r.household_id
"""
LINE = "id, raw, status, quantity, quantity_max, unit, food, qty_start, qty_end"


@router.get("")
async def list_recipes(household: CurrentHousehold):
    # Row-level security limits this to our own recipes and those shared with us.
    lines = ", ARRAY(SELECT i.food || E'\\t' || i.raw FROM ingredient i WHERE i.recipe_id = r.id AND i.food IS NOT NULL) AS lines"
    async with household.tx() as conn:
        rows = await conn.fetch(SELECT.format(more=lines) + "ORDER BY lower(r.title), r.id", household.id)
    return [_with_foods(r) for r in rows]


def _with_foods(row: asyncpg.Record) -> dict:
    out, read = dict(row), {}
    for line in out.pop("lines"):
        food, raw = line.split("\t", 1)
        read.setdefault(food, []).append(raw)
    return {**out, "foods": sorted(read), "seasonal": sorted(seasons.fresh(read))}


async def _write_lines(conn: asyncpg.Connection, household: Household, recipe_id: UUID, raws: list[str]) -> None:
    """Replace a recipe's ingredient lines, keeping the corrections of lines left as they were."""
    kept: dict[str, list[asyncpg.Record]] = {}
    for row in await conn.fetch(
        f"DELETE FROM ingredient WHERE recipe_id = $1 AND household_id = $2 RETURNING {LINE}",
        recipe_id, household.id,
    ):
        if row["status"] == "checked":
            kept.setdefault(row["raw"], []).append(row)
    corrections = {
        r["phrase"]: r["food"]
        for r in await conn.fetch("SELECT phrase, food FROM food_correction WHERE household_id = $1", household.id)
    }
    values = []
    for raw in (part for line in raws for part in ingredients.split(line)):
        line = ingredients.read(raw, corrections)
        if not line.raw:
            continue
        if checked := kept.get(line.raw):
            c = checked.pop()
            if not checked:
                del kept[line.raw]
            read = (c["raw"], c["status"], c["quantity"], c["quantity_max"], c["unit"], c["food"],
                    c["qty_start"], c["qty_end"])
        else:
            read = (line.raw, line.status, line.quantity, line.quantity_max, line.unit, line.food,
                    line.start, line.end)
        values.append((household.id, recipe_id, len(values), *read))
    await conn.executemany(
        "INSERT INTO ingredient (household_id, recipe_id, position, raw, status, quantity, quantity_max, "
        "unit, food, qty_start, qty_end) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)",
        values,
    )


def _columns(body: RecipeBody) -> tuple:
    return (body.title, body.notes, body.source_url, body.servings, body.prep_minutes,
            body.cook_minutes, list(dict.fromkeys(body.tags)), body.steps, body.photo_id)


@asynccontextmanager
async def own_photo():
    try:
        yield
    except asyncpg.ForeignKeyViolationError:
        raise error(404, "not_found") from None


@router.post("", status_code=201)
async def create_recipe(body: RecipeBody, household: CurrentHousehold):
    async with own_photo(), household.tx() as conn:
        return {"id": await add_recipe(conn, household, body)}


async def add_recipe(conn: asyncpg.Connection, household: Household, body: RecipeBody) -> UUID:
    recipe_id = await conn.fetchval(
        "INSERT INTO recipe (household_id, created_by, title, notes, source_url, servings, "
        "prep_minutes, cook_minutes, tags, steps, photo_id) "
        "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11) RETURNING id",
        household.id, household.account.id, *_columns(body),
    )
    await _write_lines(conn, household, recipe_id, body.ingredients)
    return recipe_id


class ImportBody(BaseModel):
    url: Url


@router.post("/import")
async def import_recipe(body: ImportBody, household: CurrentHousehold):
    """Read a recipe page into a draft. Nothing is saved until the user does."""
    return await read_page(body.url, household)


async def read_page(address: str, household: Household) -> dict:
    key = str(household.account.id)
    if import_limit.blocked(key):
        raise error(429, "too_many_imports")
    import_limit.hit(key)
    try:
        page, url = await fetch_page(address)
    except FetchError:
        raise error(422, "import_unreachable") from None
    draft = await run_in_threadpool(importer.draft, page, url)
    if not draft:
        raise error(422, "import_no_recipe")
    draft["photo_id"] = None
    if image := draft.pop("image"):
        try:
            data = await fetch_image(image)
            async with household.tx() as conn:
                draft["photo_id"] = await photos.store(conn, household.id, data)
        except (FetchError, photos.NotAPhoto, OSError):
            pass  # the recipe matters more than its picture
    return draft


@router.get("/{recipe_id}")
async def get_recipe(recipe_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        row = await conn.fetchrow(
            SELECT.format(more=", r.notes, r.steps") + "WHERE r.id = $2", household.id, recipe_id
        )
        if not row:
            raise error(404, "not_found")
        lines = await conn.fetch(f"SELECT {LINE} FROM ingredient WHERE recipe_id = $1 ORDER BY position", recipe_id)
        # Only ours: visits are never shared.
        dishes = await conn.fetch(
            "SELECT d.name, d.photo_id, d.rating, v.visited_on, p.id AS place_id, p.name AS place "
            "FROM dish d LEFT JOIN visit v ON v.id = d.visit_id JOIN place p ON p.id = coalesce(v.place_id, d.place_id) "
            "WHERE d.recipe_id = $1 AND d.household_id = $2 ORDER BY v.visited_on DESC NULLS LAST, d.id", recipe_id, household.id)
    read = {}
    for line in lines:
        if line["food"]:
            read.setdefault(line["food"], []).append(line["raw"])
    return {**dict(row), "ingredients": [dict(i) for i in lines], "seasonal": sorted(seasons.fresh(read)), "dishes": [dict(d) for d in dishes],
            "nutrition": nutrition.estimate(lines, row["servings"])}


@router.put("/{recipe_id}", status_code=204)
async def update_recipe(recipe_id: UUID, body: RecipeBody, household: CurrentHousehold):
    async with own_photo(), household.tx() as conn:
        done = await conn.fetchval(
            "UPDATE recipe SET title = $3, notes = $4, source_url = $5, servings = $6, prep_minutes = $7, "
            "cook_minutes = $8, tags = $9, steps = $10, photo_id = $11, updated_at = now() "
            "WHERE id = $1 AND household_id = $2 RETURNING id",
            recipe_id, household.id, *_columns(body),
        )
        if not done:
            raise error(404, "not_found")
        await _write_lines(conn, household, recipe_id, body.ingredients)


class Correction(BaseModel):
    quantity: Annotated[float, Field(gt=0, le=1_000_000, allow_inf_nan=False)] | None = None
    unit: str | None = None
    # Null: this line is right as written, and names no food we know.
    food: str | None = None


@router.patch("/{recipe_id}/ingredients/{ingredient_id}", status_code=204)
async def correct_ingredient(recipe_id: UUID, ingredient_id: UUID, body: Correction, household: CurrentHousehold):
    if (body.unit and body.unit not in ingredients.UNITS) or (body.food and body.food not in ingredients.foods()):
        raise error(422, "invalid")
    async with household.tx() as conn:
        # A quantity typed by hand is no longer the one standing in the text.
        raw = await conn.fetchval(
            "UPDATE ingredient SET status = 'checked', unit = $5, food = $6, quantity = $4, "
            "  quantity_max = CASE WHEN quantity = $4 THEN quantity_max END, "
            "  qty_start = CASE WHEN quantity = $4 THEN qty_start END, "
            "  qty_end = CASE WHEN quantity = $4 THEN qty_end END "
            "WHERE id = $1 AND recipe_id = $2 AND household_id = $3 AND status <> 'heading' RETURNING raw",
            ingredient_id, recipe_id, household.id, body.quantity, body.unit, body.food,
        )
        if raw is None:
            raise error(404, "not_found")
        read = ingredients.read(raw)
        phrase = ingredients.phrase_key(read.phrase)
        if body.food and phrase and body.food != read.food:
            await conn.execute(
                "INSERT INTO food_correction (household_id, phrase, food) VALUES ($1, $2, $3) "
                "ON CONFLICT (household_id, phrase) DO UPDATE SET food = excluded.food",
                household.id, phrase, body.food,
            )


@router.delete("/{recipe_id}", status_code=204)
async def delete_recipe(recipe_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval(
            "DELETE FROM recipe WHERE id = $1 AND household_id = $2 RETURNING id",
            recipe_id, household.id,
        )
    if not done:
        raise error(404, "not_found")


@router.post("/{recipe_id}/copy", status_code=201)
async def copy_recipe(recipe_id: UUID, household: CurrentHousehold):
    """Keep our own version of a recipe we can see, independent from the original."""
    async with household.tx() as conn:
        photo = await conn.fetchval("SELECT photo_id FROM recipe WHERE id = $1", recipe_id)
        new_id = await conn.fetchval(
            "INSERT INTO recipe (household_id, created_by, title, notes, source_url, servings, "
            "prep_minutes, cook_minutes, tags, steps, photo_id) "
            "SELECT $2, $3, title, notes, source_url, servings, prep_minutes, cook_minutes, tags, steps, $4 "
            "FROM recipe WHERE id = $1 RETURNING id",
            recipe_id, household.id, household.account.id,
            await photos.copy(conn, photo, household.id) if photo else None,
        )
        if not new_id:
            raise error(404, "not_found")
        await conn.execute(
            "INSERT INTO ingredient (household_id, recipe_id, position, raw, status, quantity, quantity_max, "
            "unit, food, qty_start, qty_end) "
            "SELECT $2, $3, position, raw, status, quantity, quantity_max, unit, food, qty_start, qty_end "
            "FROM ingredient WHERE recipe_id = $1",
            recipe_id, household.id, new_id,
        )
    return {"id": new_id}


# ----------------------------------------------------------------- sharing


@router.get("/{recipe_id}/shares")
async def list_shares(recipe_id: UUID, household: CurrentHousehold):
    return await sharing.shares("recipe", recipe_id, household)


@router.put("/{recipe_id}/shares/{other_id}", status_code=204)
async def share_recipe(recipe_id: UUID, other_id: UUID, household: CurrentHousehold):
    await sharing.share("recipe", recipe_id, other_id, household)


@router.delete("/{recipe_id}/shares/{other_id}", status_code=204)
async def unshare_recipe(recipe_id: UUID, other_id: UUID, household: CurrentHousehold):
    await sharing.unshare("recipe", recipe_id, other_id, household)
