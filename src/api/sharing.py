"""Sharing one item with a linked household. `column` is share_grant's, never user input."""

from typing import Literal
from uuid import UUID

import asyncpg

from api.deps import Household, error

Kind = Literal["recipe", "place"]


async def _own(conn: asyncpg.Connection, kind: Kind, item: UUID, household: Household) -> None:
    if not await conn.fetchval(f"SELECT 1 FROM {kind} WHERE id = $1 AND household_id = $2", item, household.id):
        raise error(404, "not_found")


async def shares(kind: Kind, item: UUID, household: Household) -> list[UUID]:
    """The linked households that can read this item of ours."""
    async with household.tx() as conn:
        await _own(conn, kind, item, household)
        rows = await conn.fetch(
            f"SELECT to_household_id FROM share_grant WHERE {kind}_id = $1 AND from_household_id = $2",
            item, household.id)
    return [r["to_household_id"] for r in rows]


async def share(kind: Kind, item: UUID, other: UUID, household: Household) -> None:
    try:
        async with household.tx() as conn:
            # Checked first: ON CONFLICT would otherwise answer "done" to a household
            # asking about someone else's existing share.
            await _own(conn, kind, item, household)
            await conn.execute(
                f"INSERT INTO share_grant (from_household_id, to_household_id, {kind}_id, created_by) "
                f"VALUES ($1, $2, $3, $4) ON CONFLICT ({kind}_id, to_household_id) DO NOTHING",
                household.id, other, item, household.account.id)
    except asyncpg.ForeignKeyViolationError:
        raise error(404, "not_found") from None  # not a linked household


async def unshare(kind: Kind, item: UUID, other: UUID, household: Household) -> None:
    """Stop sharing our item, or drop one shared with us (`other` is then us)."""
    async with household.tx() as conn:
        done = await conn.fetchval(
            f"DELETE FROM share_grant WHERE {kind}_id = $1 AND to_household_id = $2 "
            "AND $3 IN (from_household_id, to_household_id) RETURNING id", item, other, household.id)
    if not done:
        raise error(404, "not_found")
