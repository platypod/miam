"""Who eats here: allergies, diets and tastes, of members and guests. Private to the household."""

from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

import diet
import ingredients
from api.deps import CurrentHousehold, Household, error

router = APIRouter(prefix="/api/h/{household_id}")
MAX_GUESTS = 200


def _known(food: str) -> str:
    if food not in ingredients.foods():
        raise ValueError("unknown food")
    return food


Foods = Annotated[list[Annotated[str, AfterValidator(_known)]], Field(max_length=100)]
FIELDS = ("allergens", "allergy_foods", "diets", "dislikes", "likes", "cuisines")


class PersonBody(BaseModel):
    # Ignored for a member, whose name is the account's.
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""
    allergens: Annotated[list[Literal[diet.ALLERGENS]], Field(max_length=20)] = []
    allergy_foods: Foods = []
    diets: Annotated[list[Literal[tuple(diet.DIETS)]], Field(max_length=10)] = []
    dislikes: Foods = []
    likes: Foods = []
    cuisines: Annotated[list[Annotated[str, StringConstraints(max_length=40)]], Field(max_length=50)] = []


async def people(conn: asyncpg.Connection, household: Household) -> list[dict]:
    """Members, then guests. `filled` is false when nobody said anything: not the same as "no allergy"."""
    rows = await conn.fetch(
        "SELECT a.id, a.name, false AS guest, p.id IS NOT NULL AS filled, "
        + ", ".join(f"coalesce(p.{f}, '{{}}') AS {f}" for f in FIELDS) +
        " FROM membership m JOIN account a ON a.id = m.account_id "
        "LEFT JOIN person p ON p.household_id = m.household_id AND p.account_id = m.account_id "
        "WHERE m.household_id = $1 "
        f"UNION ALL SELECT id, name, true, true, {', '.join(FIELDS)} FROM person "
        "WHERE household_id = $1 AND account_id IS NULL ORDER BY guest, name, id", household.id)
    return [dict(r) for r in rows]


@router.get("/people")
async def list_people(household: CurrentHousehold):
    async with household.tx() as conn:
        return await people(conn, household)


def _values(body: PersonBody) -> list[list[str]]:
    return [list(dict.fromkeys(getattr(body, f))) for f in FIELDS]


@router.post("/people", status_code=201)
async def add_guest(body: PersonBody, household: CurrentHousehold):
    if not body.name:
        raise error(422, "invalid")
    async with household.tx() as conn:
        if await conn.fetchval("SELECT count(*) FROM person WHERE household_id = $1", household.id) >= MAX_GUESTS:
            raise error(422, "invalid")
        return {"id": await conn.fetchval(
            f"INSERT INTO person (household_id, name, {', '.join(FIELDS)}) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING id", household.id, body.name, *_values(body))}


@router.put("/people/{person_id}", status_code=204)
async def update_person(person_id: UUID, body: PersonBody, household: CurrentHousehold):
    """Any member may fill anyone's: parents do it for their children."""
    sets = ", ".join(f"{f} = ${n}" for n, f in enumerate(FIELDS, 3))
    async with household.tx() as conn:
        if await conn.fetchval(
            "SELECT 1 FROM membership WHERE household_id = $1 AND account_id = $2", household.id, person_id):
            await conn.execute(
                f"INSERT INTO person (household_id, id, account_id, {', '.join(FIELDS)}) "
                f"VALUES ($1, $2, $2, $3, $4, $5, $6, $7, $8) ON CONFLICT (household_id, id) DO UPDATE SET {sets}",
                household.id, person_id, *_values(body))
        elif not await conn.fetchval(
            f"UPDATE person SET {sets}, name = coalesce(nullif($9, ''), name) "
            "WHERE household_id = $1 AND id = $2 AND account_id IS NULL RETURNING id",
            household.id, person_id, *_values(body), body.name):
            raise error(404, "not_found")


@router.delete("/people/{person_id}", status_code=204)
async def delete_person(person_id: UUID, household: CurrentHousehold):
    """Forgets a guest, or empties a member's profile."""
    async with household.tx() as conn:
        if not await conn.fetchval("DELETE FROM person WHERE household_id = $1 AND id = $2 RETURNING id",
                                   household.id, person_id):
            raise error(404, "not_found")


@router.get("/recipes/{recipe_id}/people")
async def who_can_eat(recipe_id: UUID, household: CurrentHousehold):
    """This recipe against each profile that has an allergy or a diet."""
    async with household.tx() as conn:
        title = await conn.fetchval("SELECT title FROM recipe WHERE id = $1", recipe_id)
        if title is None:
            raise error(404, "not_found")
        lines = await conn.fetch("SELECT raw, status, food FROM ingredient WHERE recipe_id = $1 ORDER BY position", recipe_id)
        everyone = await people(conn, household)
    meal = diet.dish(lines, title)
    return [{"id": p["id"], "person": p["name"], **diet.check(meal, p)} for p in everyone if diet.needs(p)]
