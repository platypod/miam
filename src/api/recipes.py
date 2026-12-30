"""Recipes: only what sharing needs for now. Step 2 of the design adds the rest."""

from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints

from api.deps import CurrentHousehold, error

router = APIRouter(prefix="/api/h/{household_id}/recipes")

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Url = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[hH][tT][tT][pP][sS]?://\S+$", max_length=2000)
]


class RecipeBody(BaseModel):
    title: Title
    notes: Annotated[str, Field(max_length=20000)] = ""
    source_url: Url | None = None


# `shared_by` is null for our own recipes, and names the household otherwise.
SELECT = """
    SELECT r.id, r.title, r.notes, r.source_url, r.updated_at,
           CASE WHEN r.household_id <> $1 THEN h.name END AS shared_by
    FROM recipe r LEFT JOIN household h ON h.id = r.household_id
"""


@router.get("")
async def list_recipes(household: CurrentHousehold):
    # Row-level security limits this to our own recipes and those shared with us.
    async with household.tx() as conn:
        rows = await conn.fetch(SELECT + "ORDER BY lower(r.title), r.id", household.id)
    return [dict(r) for r in rows]


@router.post("", status_code=201)
async def create_recipe(body: RecipeBody, household: CurrentHousehold):
    async with household.tx() as conn:
        recipe_id = await conn.fetchval(
            "INSERT INTO recipe (household_id, title, notes, source_url, created_by) "
            "VALUES ($1, $2, $3, $4, $5) RETURNING id",
            household.id, body.title, body.notes, body.source_url, household.account.id,
        )
    return {"id": recipe_id}


@router.get("/{recipe_id}")
async def get_recipe(recipe_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        row = await conn.fetchrow(SELECT + "WHERE r.id = $2", household.id, recipe_id)
    if not row:
        raise error(404, "not_found")
    return dict(row)


@router.put("/{recipe_id}", status_code=204)
async def update_recipe(recipe_id: UUID, body: RecipeBody, household: CurrentHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval(
            "UPDATE recipe SET title = $3, notes = $4, source_url = $5, updated_at = now() "
            "WHERE id = $1 AND household_id = $2 RETURNING id",
            recipe_id, household.id, body.title, body.notes, body.source_url,
        )
    if not done:
        raise error(404, "not_found")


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
            "INSERT INTO recipe (household_id, title, notes, source_url, created_by) "
            "SELECT $2, title, notes, source_url, $3 FROM recipe WHERE id = $1 RETURNING id",
            recipe_id, household.id, household.account.id,
        )
    if not new_id:
        raise error(404, "not_found")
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
