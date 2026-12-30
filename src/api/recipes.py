"""Recipes: writing, importing, correcting what the app read, and sharing."""

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints
from starlette.concurrency import run_in_threadpool

import importer
import ingredients
from api.deps import CurrentAccount, CurrentHousehold, Household, error
from fetch import FetchError, fetch_page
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


@food_router.get("")
async def list_foods(_: CurrentAccount):
    """The foods the app knows. Common to everyone."""
    return [{"id": f.id, "fr": f.fr, "en": f.en} for f in ingredients.foods().values()]


# `shared_by` is null for our own recipes, and names the household otherwise.
SELECT = """
    SELECT r.id, r.title, r.source_url, r.servings, r.prep_minutes, r.cook_minutes, r.tags,
           CASE WHEN r.household_id <> $1 THEN h.name END AS shared_by {more}
    FROM recipe r LEFT JOIN household h ON h.id = r.household_id
"""
LINE = "id, raw, status, quantity, quantity_max, unit, food, qty_start, qty_end"


@router.get("")
async def list_recipes(household: CurrentHousehold):
    # Row-level security limits this to our own recipes and those shared with us.
    foods = ", ARRAY(SELECT DISTINCT i.food FROM ingredient i WHERE i.recipe_id = r.id AND i.food IS NOT NULL) AS foods"
    async with household.tx() as conn:
        rows = await conn.fetch(SELECT.format(more=foods) + "ORDER BY lower(r.title), r.id", household.id)
    return [dict(r) for r in rows]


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
            body.cook_minutes, list(dict.fromkeys(body.tags)), body.steps)


@router.post("", status_code=201)
async def create_recipe(body: RecipeBody, household: CurrentHousehold):
    async with household.tx() as conn:
        recipe_id = await conn.fetchval(
            "INSERT INTO recipe (household_id, created_by, title, notes, source_url, servings, "
            "prep_minutes, cook_minutes, tags, steps) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10) RETURNING id",
            household.id, household.account.id, *_columns(body),
        )
        await _write_lines(conn, household, recipe_id, body.ingredients)
    return {"id": recipe_id}


class ImportBody(BaseModel):
    url: Url


@router.post("/import")
async def import_recipe(body: ImportBody, household: CurrentHousehold):
    """Read a recipe page into a draft. Nothing is saved until the user does."""
    key = str(household.account.id)
    if import_limit.blocked(key):
        raise error(429, "too_many_imports")
    import_limit.hit(key)
    try:
        page, url = await fetch_page(body.url)
    except FetchError:
        raise error(422, "import_unreachable") from None
    draft = await run_in_threadpool(importer.draft, page, url)
    if not draft:
        raise error(422, "import_no_recipe")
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
    return {**dict(row), "ingredients": [dict(i) for i in lines]}


@router.put("/{recipe_id}", status_code=204)
async def update_recipe(recipe_id: UUID, body: RecipeBody, household: CurrentHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval(
            "UPDATE recipe SET title = $3, notes = $4, source_url = $5, servings = $6, prep_minutes = $7, "
            "cook_minutes = $8, tags = $9, steps = $10, updated_at = now() "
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
        new_id = await conn.fetchval(
            "INSERT INTO recipe (household_id, created_by, title, notes, source_url, servings, "
            "prep_minutes, cook_minutes, tags, steps) "
            "SELECT $2, $3, title, notes, source_url, servings, prep_minutes, cook_minutes, tags, steps "
            "FROM recipe WHERE id = $1 RETURNING id",
            recipe_id, household.id, household.account.id,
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
    """The linked households that can read this recipe of ours."""
    async with household.tx() as conn:
        if not await conn.fetchval(
            "SELECT 1 FROM recipe WHERE id = $1 AND household_id = $2", recipe_id, household.id
        ):
            raise error(404, "not_found")
        rows = await conn.fetch(
            "SELECT to_household_id FROM share_grant "
            "WHERE recipe_id = $1 AND from_household_id = $2",
            recipe_id, household.id,
        )
    return [r["to_household_id"] for r in rows]


@router.put("/{recipe_id}/shares/{other_id}", status_code=204)
async def share_recipe(recipe_id: UUID, other_id: UUID, household: CurrentHousehold):
    try:
        async with household.tx() as conn:
            # Checked first: ON CONFLICT would otherwise answer "done" to a household
            # asking about someone else's existing share.
            if not await conn.fetchval(
                "SELECT 1 FROM recipe WHERE id = $1 AND household_id = $2", recipe_id, household.id
            ):
                raise error(404, "not_found")
            await conn.execute(
                "INSERT INTO share_grant (from_household_id, to_household_id, recipe_id, created_by) "
                "VALUES ($1, $2, $3, $4) ON CONFLICT (recipe_id, to_household_id) DO NOTHING",
                household.id, other_id, recipe_id, household.account.id,
            )
    except asyncpg.ForeignKeyViolationError:
        # Not a linked household.
        raise error(404, "not_found") from None


@router.delete("/{recipe_id}/shares/{other_id}", status_code=204)
async def unshare_recipe(recipe_id: UUID, other_id: UUID, household: CurrentHousehold):
    """Stop sharing our recipe, or drop one shared with us (`other_id` is then us)."""
    async with household.tx() as conn:
        done = await conn.fetchval(
            "DELETE FROM share_grant WHERE recipe_id = $1 AND to_household_id = $2 "
            "AND $3 IN (from_household_id, to_household_id) RETURNING id",
            recipe_id, other_id, household.id,
        )
    if not done:
        raise error(404, "not_found")
