"""Group votes. The household asks; anyone holding the link answers, without an account.

A link opens one vote: PostgreSQL shows nothing else to `db.vote_tx`. Voters get titles and
totals. They never learn who cannot eat what, nor who refused.
"""

import json
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field, StringConstraints, model_validator

import db
from api.deps import CurrentHousehold, Household, error
from config import settings
from security import new_token, token_hash

router = APIRouter(prefix="/api/h/{household_id}/votes")
link_router = APIRouter(prefix="/api/vote")

MAX_BALLOTS = 100
MAX_OPEN = 50
READABLE = timedelta(days=2)  # the result, after the vote closed
KEPT = timedelta(days=30)

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class OptionBody(BaseModel):
    kind: Literal["recipe", "leftover", "place", "text"]
    title: Title
    recipe_id: UUID | None = None
    place_id: UUID | None = None
    stock_id: UUID | None = None


class VoteBody(BaseModel):
    title: Title
    day: date
    meal: Literal["lunch", "dinner"]
    hours: Annotated[int, Field(ge=1, le=24 * 7)] = 24
    options: Annotated[list[OptionBody], Field(min_length=2, max_length=10)]

    @model_validator(mode="after")
    def different(self):
        if len({o.title.lower() for o in self.options}) < len(self.options):
            raise ValueError("two options have the same title")
        return self


async def _read(conn: asyncpg.Connection, vote: asyncpg.Record) -> dict:
    """What a voter may see. The household gets the ids and the link on top of it."""
    options = await conn.fetch("SELECT id, title FROM vote_option WHERE vote_id = $1 ORDER BY position", vote["id"])
    ballots = [(b["name"], json.loads(b["marks"])) for b in await conn.fetch(
        "SELECT name, marks FROM ballot WHERE vote_id = $1 ORDER BY created_at, voter", vote["id"])]
    counted = []
    for o in options:
        marks = [m.get(str(o["id"])) for _, m in ballots]
        counted.append({"id": o["id"], "title": o["title"], **{k: marks.count(k) for k in ("yes", "ok", "no")}})
    # One "no" is a veto. Then the most wanted; several when they are level.
    left = [o for o in counted if not o["no"]] if ballots else []
    best = max((2 * o["yes"] + o["ok"] for o in left), default=0)
    return {
        "title": vote["title"], "day": vote["day"], "meal": vote["meal"], "closes_at": vote["closes_at"],
        "open": vote["closes_at"] > datetime.now(UTC), "options": counted, "voters": [name for name, _ in ballots],
        "leading": [o["id"] for o in left if 2 * o["yes"] + o["ok"] == best],
    }


# ----------------------------------------------------------- the household


@router.get("")
async def list_votes(household: CurrentHousehold):
    async with household.tx() as conn:
        rows = await conn.fetch(
            "SELECT id, title, closes_at, closes_at > now() AS open, "
            "(SELECT count(*) FROM ballot b WHERE b.vote_id = v.id) AS voters "
            "FROM vote v WHERE household_id = $1 ORDER BY created_at DESC LIMIT 20", household.id)
    return [dict(r) for r in rows]


@router.post("", status_code=201)
async def create_vote(body: VoteBody, household: CurrentHousehold):
    async with household.tx() as conn:
        await conn.execute("DELETE FROM vote WHERE household_id = $1 AND closes_at < now() - $2::interval", household.id, KEPT)
        if await conn.fetchval("SELECT count(*) FROM vote WHERE household_id = $1 AND closes_at > now()", household.id) >= MAX_OPEN:
            raise error(422, "too_many_votes")
        closes = datetime.now(UTC) + timedelta(hours=body.hours)
        vote_id = await conn.fetchval(
            "INSERT INTO vote (household_id, title, token, day, meal, created_by, closes_at, expires_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING id",
            household.id, body.title, new_token(), body.day, body.meal, household.account.id, closes, closes + READABLE)
        for n, o in enumerate(body.options):
            # Read back through row-level security: an id we may not see becomes nothing.
            await conn.execute(
                "INSERT INTO vote_option (household_id, vote_id, position, kind, title, recipe_id, place_id, stock_id) "
                "VALUES ($1, $2, $3, $4, $5, (SELECT id FROM recipe WHERE id = $6), (SELECT id FROM place WHERE id = $7), "
                "(SELECT id FROM stock_item WHERE household_id = $1 AND id = $8))",
                household.id, vote_id, n, o.kind, o.title, o.recipe_id, o.place_id, o.stock_id)
    return {"id": vote_id}


async def _own(conn: asyncpg.Connection, vote_id: UUID, household: Household) -> asyncpg.Record:
    vote = await conn.fetchrow("SELECT * FROM vote WHERE id = $1 AND household_id = $2", vote_id, household.id)
    if not vote:
        raise error(404, "not_found")
    return vote


@router.get("/{vote_id}")
async def get_vote(vote_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        vote = await _own(conn, vote_id, household)
        out = await _read(conn, vote)
        ids = {r["id"]: dict(r) for r in await conn.fetch(
            "SELECT id, kind, recipe_id, place_id, stock_id FROM vote_option WHERE vote_id = $1", vote_id)}
    # After '#', so the token never reaches a server or proxy log.
    return {**out, "options": [{**o, **ids[o["id"]]} for o in out["options"]],
            "url": f"{settings.public_url}/vote#{vote['token']}"}


@router.post("/{vote_id}/close", status_code=204)
async def close_vote(vote_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        await _own(conn, vote_id, household)
        await conn.execute(
            "UPDATE vote SET closes_at = now(), expires_at = now() + $2::interval WHERE id = $1 AND closes_at > now()",
            vote_id, READABLE)


@router.delete("/{vote_id}", status_code=204)
async def delete_vote(vote_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        await _own(conn, vote_id, household)
        await conn.execute("DELETE FROM vote WHERE id = $1", vote_id)


# ----------------------------------------------------- whoever has the link


class LinkBody(BaseModel):
    token: Annotated[str, Field(min_length=1, max_length=200)]
    # Made and kept by the voter's browser: lets them, and nobody else, change their answer.
    voter: Annotated[str, Field(max_length=200)] = ""


class BallotBody(LinkBody):
    voter: Annotated[str, Field(min_length=20, max_length=200)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    marks: Annotated[dict[UUID, Literal["yes", "ok", "no"]], Field(max_length=10)]


async def _linked(conn: asyncpg.Connection) -> asyncpg.Record:
    vote = await conn.fetchrow("SELECT id, household_id, title, day, meal, closes_at FROM vote WHERE id = app_vote()")
    if not vote:
        raise error(404, "vote_over")
    return vote


async def _answer(conn: asyncpg.Connection, vote: asyncpg.Record, voter: str) -> dict:
    mine = await conn.fetchrow(
        "SELECT name, marks FROM ballot WHERE vote_id = $1 AND voter = $2", vote["id"], token_hash(voter))
    return {**await _read(conn, vote), "mine": mine and {"name": mine["name"], "marks": json.loads(mine["marks"])}}


@link_router.post("/open")
async def open_vote(body: LinkBody):
    async with db.vote_tx(body.token) as conn:
        return await _answer(conn, await _linked(conn), body.voter)


@link_router.post("/cast")
async def cast_ballot(body: BallotBody):
    async with db.vote_tx(body.token) as conn:
        vote = await _linked(conn)
        if vote["closes_at"] <= datetime.now(UTC):
            raise error(409, "vote_closed")
        options = {r["id"] for r in await conn.fetch("SELECT id FROM vote_option WHERE vote_id = $1", vote["id"])}
        if set(body.marks) != options:
            raise error(422, "invalid")
        # One at a time per vote, so that the limit holds.
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 1))", str(vote["id"]))
        voter = token_hash(body.voter)
        others = await conn.fetchval("SELECT count(*) FROM ballot WHERE vote_id = $1 AND voter <> $2", vote["id"], voter)
        if others >= MAX_BALLOTS:
            raise error(409, "vote_full")
        await conn.execute(
            "INSERT INTO ballot (vote_id, household_id, voter, name, marks) VALUES ($1, $2, $3, $4, $5::jsonb) "
            "ON CONFLICT (vote_id, voter) DO UPDATE SET name = excluded.name, marks = excluded.marks",
            vote["id"], vote["household_id"], voter, body.name, json.dumps({str(k): v for k, v in body.marks.items()}))
        return await _answer(conn, vote, body.voter)
