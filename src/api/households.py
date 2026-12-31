"""Households, members, invitations, and links between households."""

from datetime import timedelta
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints

import db
import geocode
import photos
from api.deps import CurrentAccount, CurrentHousehold, OwnedHousehold, error
from config import settings
from security import new_token, token_hash

router = APIRouter(prefix="/api")

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class HouseholdBody(BaseModel):
    name: Name


class HomeBody(BaseModel):
    lat: Annotated[float, Field(ge=-90, le=90)]
    lon: Annotated[float, Field(ge=-180, le=180)]
    label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""


class RoleBody(BaseModel):
    role: Literal["owner", "member"]


class InvitationBody(BaseModel):
    kind: Literal["member", "link"]


class TokenBody(BaseModel):
    token: str


class AcceptBody(TokenBody):
    # For a link: which of my households to connect.
    household_id: UUID | None = None


# -------------------------------------------------------------- households


@router.get("/households")
async def my_households(account: CurrentAccount):
    async with db.tx(account.id) as conn:
        rows = await conn.fetch(
            "SELECT h.id, h.name, m.role, o.lat, o.lon, o.label FROM household h JOIN membership m ON m.household_id = h.id "
            "LEFT JOIN household_home o ON o.household_id = h.id "
            "WHERE m.account_id = $1 ORDER BY m.created_at, h.id",
            account.id,
        )
    return [{"id": r["id"], "name": r["name"], "role": r["role"],
             "home": {"lat": r["lat"], "lon": r["lon"], "label": r["label"]} if r["label"] else None} for r in rows]


@router.post("/households", status_code=201)
async def create_household(body: HouseholdBody, account: CurrentAccount):
    async with db.system_tx() as conn:
        household_id = await conn.fetchval(
            "INSERT INTO household (name) VALUES ($1) RETURNING id", body.name
        )
        await conn.execute(
            "INSERT INTO membership (household_id, account_id, role) VALUES ($1, $2, 'owner')",
            household_id, account.id,
        )
    return {"id": household_id, "name": body.name, "role": "owner", "home": None}


@router.patch("/h/{household_id}", status_code=204)
async def rename_household(body: HouseholdBody, household: OwnedHousehold):
    async with household.tx() as conn:
        await conn.execute("UPDATE household SET name = $2 WHERE id = $1", household.id, body.name)


@router.put("/h/{household_id}/home", status_code=204)
async def set_home(body: HomeBody, household: CurrentHousehold):
    """Where searches start for everyone in the household. Any member. The point is kept to about a hundred metres."""
    label = body.label or await geocode.address_at(body.lat, body.lon) or f"{body.lat:.3f}, {body.lon:.3f}"
    async with household.tx() as conn:
        await conn.execute("INSERT INTO household_home (household_id, lat, lon, label) VALUES ($1, $2, $3, $4) "
                           "ON CONFLICT (household_id) DO UPDATE SET lat = excluded.lat, lon = excluded.lon, label = excluded.label",
                           household.id, round(body.lat, 3), round(body.lon, 3), label[:200])


@router.delete("/h/{household_id}/home", status_code=204)
async def forget_home(household: CurrentHousehold):
    async with household.tx() as conn:
        await conn.execute("DELETE FROM household_home WHERE household_id = $1", household.id)


@router.delete("/h/{household_id}", status_code=204)
async def delete_household(household: OwnedHousehold):
    async with household.tx() as conn:
        await conn.execute("DELETE FROM household WHERE id = $1", household.id)
    photos.forget(household.id)


# ----------------------------------------------------------------- members


@router.get("/h/{household_id}/members")
async def list_members(household: CurrentHousehold):
    async with household.tx() as conn:
        rows = await conn.fetch(
            "SELECT a.id, a.name, m.role FROM membership m JOIN account a ON a.id = m.account_id "
            "WHERE m.household_id = $1 ORDER BY m.created_at, a.id",
            household.id,
        )
    return [dict(r) for r in rows]


async def _keep_an_owner(conn: asyncpg.Connection, household_id: UUID, leaving: UUID) -> None:
    # The lock stops two owners from leaving at the same moment.
    await conn.execute("SELECT 1 FROM household WHERE id = $1 FOR UPDATE", household_id)
    others = await conn.fetchval(
        "SELECT count(*) FROM membership "
        "WHERE household_id = $1 AND role = 'owner' AND account_id <> $2",
        household_id, leaving,
    )
    if not others:
        raise error(409, "last_owner")


async def _revoke(conn: asyncpg.Connection, household_id: UUID, account_id: UUID) -> None:
    """No longer an owner: the invitations they made, and may have kept, stop working."""
    await conn.execute("DELETE FROM invitation WHERE household_id = $1 AND created_by = $2 AND used_at IS NULL",
                       household_id, account_id)


@router.patch("/h/{household_id}/members/{account_id}", status_code=204)
async def change_role(account_id: UUID, body: RoleBody, household: OwnedHousehold):
    async with household.tx() as conn:
        if body.role == "member":
            await _keep_an_owner(conn, household.id, account_id)
            await _revoke(conn, household.id, account_id)
        done = await conn.fetchval(
            "UPDATE membership SET role = $3 WHERE household_id = $1 AND account_id = $2 "
            "RETURNING account_id",
            household.id, account_id, body.role,
        )
        if not done:
            raise error(404, "not_found")


@router.delete("/h/{household_id}/members/{account_id}", status_code=204)
async def remove_member(account_id: UUID, household: CurrentHousehold):
    """Owners remove anyone; a member may only leave."""
    if household.role != "owner" and account_id != household.account.id:
        raise error(403, "owner_only")
    async with household.tx() as conn:
        role = await conn.fetchval(
            "SELECT role FROM membership WHERE household_id = $1 AND account_id = $2",
            household.id, account_id,
        )
        if role is None:
            raise error(404, "not_found")
        if role == "owner":
            await _keep_an_owner(conn, household.id, account_id)
        await _revoke(conn, household.id, account_id)
        await conn.execute(
            "DELETE FROM membership WHERE household_id = $1 AND account_id = $2",
            household.id, account_id,
        )


# ------------------------------------------------------------- invitations


async def create_invitation(
    conn: asyncpg.Connection, kind: str, household_id: UUID | None, account_id: UUID
) -> dict:
    token = new_token()
    row = await conn.fetchrow(
        "INSERT INTO invitation (kind, household_id, token_hash, created_by, expires_at) "
        "VALUES ($1, $2, $3, $4, now() + $5) RETURNING id, kind, expires_at",
        kind, household_id, token_hash(token), account_id, timedelta(days=settings.invitation_days),
    )
    # After '#', so the token never reaches a server or proxy log.
    return {**dict(row), "url": f"{settings.public_url}/join#{token}"}


async def consume_invitation(
    conn: asyncpg.Connection, token: str, kinds: tuple[str, ...]
) -> asyncpg.Record:
    """Use an invitation once. Any later error in the transaction gives it back."""
    row = await conn.fetchrow(
        "UPDATE invitation SET used_at = now() WHERE token_hash = $1 AND kind = ANY($2) "
        "AND used_at IS NULL AND expires_at > now() RETURNING kind, household_id",
        token_hash(token), list(kinds),
    )
    if not row:
        raise error(404, "invitation_invalid")
    return row


@router.get("/h/{household_id}/invitations")
async def list_invitations(household: OwnedHousehold):
    async with household.tx() as conn:
        rows = await conn.fetch(
            "SELECT id, kind, created_at, expires_at FROM invitation "
            "WHERE household_id = $1 AND used_at IS NULL AND expires_at > now() "
            "ORDER BY created_at DESC",
            household.id,
        )
    return [dict(r) for r in rows]


@router.post("/h/{household_id}/invitations", status_code=201)
async def invite(body: InvitationBody, household: OwnedHousehold):
    async with household.tx() as conn:
        return await create_invitation(conn, body.kind, household.id, household.account.id)


@router.delete("/h/{household_id}/invitations/{invitation_id}", status_code=204)
async def revoke_invitation(invitation_id: UUID, household: OwnedHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval(
            "DELETE FROM invitation WHERE id = $1 AND household_id = $2 RETURNING id",
            invitation_id, household.id,
        )
        if not done:
            raise error(404, "not_found")


@router.post("/invitations/preview")
async def preview_invitation(body: TokenBody):
    """What an invitation is for. Works signed out: the token is the permission."""
    async with db.system_tx() as conn:
        row = await conn.fetchrow(
            "SELECT i.kind, h.name AS household FROM invitation i "
            "LEFT JOIN household h ON h.id = i.household_id "
            "WHERE i.token_hash = $1 AND i.used_at IS NULL AND i.expires_at > now()",
            token_hash(body.token),
        )
    if not row:
        raise error(404, "invitation_invalid")
    return dict(row)


@router.post("/invitations/accept")
async def accept_invitation(body: AcceptBody, account: CurrentAccount):
    async with db.system_tx() as conn:
        invitation = await consume_invitation(conn, body.token, ("member", "link"))
        inviting = invitation["household_id"]
        try:
            if invitation["kind"] == "member":
                await conn.execute(
                    "INSERT INTO membership (household_id, account_id) VALUES ($1, $2)",
                    inviting, account.id,
                )
                return {"household_id": inviting}
            owner = await conn.fetchval(
                "SELECT role = 'owner' FROM membership WHERE household_id = $1 AND account_id = $2",
                body.household_id, account.id,
            )
            if not owner:
                raise error(403, "owner_only")
            if inviting == body.household_id:
                raise error(409, "same_household")
            await conn.execute(
                "INSERT INTO household_link (household_id, other_id) VALUES ($1, $2), ($2, $1)",
                inviting, body.household_id,
            )
            return {"household_id": body.household_id}
        except asyncpg.UniqueViolationError:
            raise error(409, "already_joined") from None


# ------------------------------------------------------------------- links


@router.get("/h/{household_id}/links")
async def list_links(household: CurrentHousehold):
    async with household.tx() as conn:
        rows = await conn.fetch(
            "SELECT h.id, h.name FROM household_link l JOIN household h ON h.id = l.other_id "
            "WHERE l.household_id = $1 ORDER BY lower(h.name), h.id",
            household.id,
        )
    return [dict(r) for r in rows]


@router.delete("/h/{household_id}/links/{other_id}", status_code=204)
async def unlink(other_id: UUID, household: OwnedHousehold):
    """Either side can end a link. Every share between the two goes with it."""
    async with household.tx() as conn:
        rows = await conn.fetch(
            "DELETE FROM household_link WHERE (household_id, other_id) IN (($1, $2), ($2, $1)) "
            "RETURNING other_id",
            household.id, other_id,
        )
        if not rows:
            raise error(404, "not_found")
