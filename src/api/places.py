"""Eating out: a household's places and visits, and finding new ones."""

import asyncio
import re
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Path, Query, UploadFile
from pydantic import BaseModel, Field, StringConstraints, model_validator
from starlette.concurrency import run_in_threadpool

import closures
import habits
import geocode
import hours
import names
import osm
import place_import
import place_links
import site_checks
from api import sharing
from api.deps import CurrentAccount, CurrentHousehold, Household, error
from api.recipes import Tag, Url, import_limit
from config import settings
from fetch import FetchError, fetch_page, follow

router = APIRouter(prefix="/api/h/{household_id}/places")
visit_router = APIRouter(prefix="/api/h/{household_id}/visits")
map_router = APIRouter(prefix="/api/map")

Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]
Rating = Annotated[float, Field(ge=0.5, le=5, multiple_of=0.5)]
Money = Annotated[float, Field(ge=0, le=1_000_000, allow_inf_nan=False)]


def text(limit: int, least: int = 0):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=least, max_length=limit)]


Name = text(200, 1)


@map_router.get("")
async def map_settings(_: CurrentAccount):
    return {"tile_url": settings.tile_url, "attribution": settings.tile_attribution}


# ---------------------------------------------------------------- our places


class PlaceBody(BaseModel):
    name: Name
    osm_id: Annotated[str, Field(pattern=r"^(node|way|relation)/\d{1,19}$")] | None = None
    lat: Latitude | None = None
    lon: Longitude | None = None
    address: text(500) = ""
    cuisine: Annotated[list[Tag], Field(max_length=10)] = []
    phone: text(100) = ""
    website: Url | None = None
    source_url: Url | None = None
    opening_hours: text(1000) = ""
    siret: text(20) = ""
    status: Literal["to_try", "visited"] = "to_try"
    favourite: bool = False
    rating: Rating | None = None
    notes: Annotated[str, Field(max_length=20000)] = ""
    tags: Annotated[list[Tag], Field(max_length=20)] = []

    @model_validator(mode="after")
    def whole_position(self):
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon go together")
        return self


COLUMNS = ("name", "osm_id", "lat", "lon", "address", "cuisine", "phone", "website", "source_url",
           "opening_hours", "siret", "status", "favourite", "rating", "notes", "tags")
INSERT = (f"INSERT INTO place (household_id, created_by, {', '.join(COLUMNS)}) VALUES ($1, $2, "
          + ", ".join(f"${n}" for n in range(3, 3 + len(COLUMNS))) + ")")

# The weekly refresh brings new hours to a place taken from OpenStreetMap.
SELECT = """
    SELECT p.id, p.name, p.osm_id, p.lat, p.lon, p.address, p.cuisine, p.status, p.favourite, p.rating, p.tags,
           coalesce(nullif(o.opening_hours, ''), p.opening_hours) AS opening_hours,
           CASE WHEN p.household_id <> $1 THEN h.name END AS shared_by, """ + hours.WANTED_PLACE + """ {more}
    FROM place p LEFT JOIN osm_place o ON o.id = p.osm_id LEFT JOIN household h ON h.id = p.household_id
""" + closures.JOIN + " "


def _values(body: PlaceBody) -> tuple:
    data = body.model_dump()
    data["tags"], data["cuisine"] = list(dict.fromkeys(body.tags)), list(dict.fromkeys(body.cuisine))
    return tuple(data[c] for c in COLUMNS)


def _with_hours(row) -> dict:
    out = dict(row)
    closed, announced, site = out.pop("closed_days"), out.pop("announced"), out.pop("site")
    today = hours.service_day(out["lat"], out["lon"], None)
    out["open"] = hours.is_open(hours.with_site(out["opening_hours"], site), out["lat"], out["lon"], closed=closed)
    out["maybe_closed"] = [] if out["open"] is False else habits.maybe(closed, today)
    out["announced"] = out["open"] is not False and hours.covers(today, announced)
    return out


async def _closed(conn: asyncpg.Connection, osm_id: str | None, place_id: UUID | None) -> list[asyncpg.Record]:
    return await conn.fetch("SELECT id, first_day, last_day FROM closed_days WHERE osm_id = $1 OR place_id = $2 "
                            "ORDER BY first_day, last_day", osm_id, place_id)


async def _with_closed(conn: asyncpg.Connection, row: dict, place_id: UUID | None, url: str | None) -> dict:
    """In full: closed days to come and past, what the past lets us expect, what the website says."""
    closed = await _closed(conn, row["osm_id"], place_id)
    notices = await conn.fetch("SELECT id, first_day, last_day, quote, sure FROM site_notice WHERE url = $1 AND NOT dismissed "
                               "AND last_day >= current_date ORDER BY first_day", url)
    today, days, text = date.today(), row["closed_days"], hours.with_site(row["opening_hours"], row["site"])
    out = _with_hours(row)
    out["week"] = hours.week(text, out["lat"], out["lon"], closed=days)
    out["site_hours"] = bool(row["site"] and row["site"][0] and not row["opening_hours"])
    out["site_due"] = await site_checks.due(conn, url)
    # Once people typed it in, there is nothing left to confirm.
    out["site_notices"] = [dict(n) for n in notices if n["sure"] or not any(c["first_day"] <= n["first_day"] and n["last_day"] <= c["last_day"] for c in closed)]
    out["closed_days"] = [dict(c) for c in closed if c["last_day"] >= today]
    out["past_closed"] = [dict(c) for c in reversed(closed) if c["last_day"] < today]
    out["closed_guesses"] = habits.guesses(days, today)
    return out


@router.get("")
async def list_places(household: CurrentHousehold):
    # Visits are never shared: a place shared with us shows none.
    more = (", (SELECT count(*) FROM visit v WHERE v.place_id = p.id) AS visits"
            ", (SELECT max(visited_on) FROM visit v WHERE v.place_id = p.id) AS last_visit")
    async with household.tx() as conn:
        rows = await conn.fetch(SELECT.format(more=more + closures.FIELDS) + "ORDER BY lower(p.name), p.id", household.id)
        rows = [await closures.tell(conn, r) for r in rows]
    return [_with_hours(r) for r in rows]


@router.post("", status_code=201)
async def create_place(body: PlaceBody, household: CurrentHousehold):
    try:
        async with household.tx() as conn:
            return {"id": await conn.fetchval(f"{INSERT} RETURNING id", household.id, household.account.id,
                                              *_values(body))}
    except asyncpg.UniqueViolationError:
        raise error(409, "place_exists") from None


# ------------------------------------------------------------------ finding

FOUND = f"{osm.FIELDS}, {hours.WANTED_OSM}, (SELECT p.id FROM place p WHERE p.osm_id = o.id AND p.household_id = $4) AS place_id"


Cuisines = Annotated[list[Annotated[str, StringConstraints(max_length=40)]], Query(max_length=30)]
Kind = Literal["", "restaurant", "fast_food", "cafe", "bar", "ice_cream"]
FoodDiet = Literal["", "vegetarian", "vegan"]


def _kinds(kind: str) -> list[str] | None:
    return {"": None, "bar": ["bar", "pub", "biergarten"]}.get(kind, [kind])


@router.get("/discover")
async def discover(
    household: CurrentHousehold, lat: Latitude, lon: Longitude,
    radius: Annotated[int, Query(ge=100, le=20_000)] = 1500,
    cuisine: Cuisines = [], kind: Kind = "", diet: FoodDiet = "", open_now: bool = False,
):
    """Food places around a point, nearest first."""
    async with household.tx() as conn:
        rows = await conn.fetch(
            f"SELECT {FOUND}, {osm.DISTANCE} AS distance FROM osm_place o "
            f"WHERE {osm.NEAR} AND {osm.DISTANCE} <= $3 AND (cardinality($5::text[]) = 0 OR o.cuisine && $5) "
            "AND ($6::text[] IS NULL OR o.kind = ANY($6)) "
            "AND ($7 = '' OR o.vegan OR ($7 = 'vegetarian' AND o.vegetarian)) "
            "ORDER BY distance LIMIT $8",
            lat, lon, float(radius), household.id, [c for c in cuisine if c], _kinds(kind), diet, 1500 if open_now else 150)
    found = [_with_hours(r) for r in rows]
    return [r for r in found if r["open"]][:150] if open_now else found


@router.get("/search")
async def search(
    household: CurrentHousehold, q: Annotated[str, Query(min_length=2, max_length=200)],
    lat: Latitude = 46.6, lon: Longitude = 2.5, addresses: bool = True,
    radius: Annotated[int | None, Query(ge=100, le=20_000)] = None,
    cuisine: Cuisines = [], kind: Kind = "", diet: FoodDiet = "", open_now: bool = False,
):
    """Known places by name, nearest first, and addresses. For "add a place".
    `hidden`: the filters left some out."""
    words = [w for w in re.split(r"[\s%_\\]+", names.plain(q)) if w]  # no LIKE wildcards
    if not words:
        return {"places": [], "addresses": [], "hidden": False}
    # "le petit nice marseille": each word is in the name or the town.
    async with household.tx() as conn:
        rows = await conn.fetch(
            f"SELECT {FOUND}, {osm.DISTANCE} AS distance FROM osm_place o "
            "WHERE $3::float8 IS NOT NULL AND (SELECT bool_and(o.search LIKE '%' || w || '%' "
            "  OR lower(o.city) LIKE '%' || w || '%') FROM unnest($5::text[]) w) "
            "AND EXISTS (SELECT 1 FROM unnest($5::text[]) w WHERE o.search LIKE '%' || w || '%') "
            "ORDER BY distance LIMIT 500",
            lat, lon, 0.0, household.id, words)
    kinds, wanted, places, hidden = _kinds(kind), {c for c in cuisine if c}, [], False
    for r in rows:
        if ((radius and r["distance"] > radius) or (kinds and r["kind"] not in kinds) or (wanted and not wanted & set(r["cuisine"]))
                or (diet and not (r["vegan"] or (diet == "vegetarian" and r["vegetarian"])))):
            hidden = True
            continue
        place = _with_hours(r)
        if open_now and not place["open"]:
            hidden = True
            continue
        places.append(place)
        if len(places) == 20:
            break
    return {"places": places, "hidden": hidden, "addresses": await geocode.search(q) if addresses else []}


async def _known(conn: asyncpg.Connection, osm_id: str, household: Household) -> dict | None:
    row = await conn.fetchrow(
        f"SELECT {osm.FIELDS}, {hours.WANTED_OSM}, (SELECT p.id FROM place p WHERE p.osm_id = o.id AND p.household_id = $2) AS place_id "
        "FROM osm_place o WHERE o.id = $1", osm_id, household.id)
    return dict(row) if row else None


@router.get("/known/{kind}/{number}")
async def known_place(kind: Literal["node", "way", "relation"], number: Annotated[int, Path(ge=1, lt=10**19)],
                      household: CurrentHousehold):
    """A place we have not saved, in full: to look at it before choosing."""
    osm_id = f"{kind}/{number}"
    async with household.tx() as conn:
        out = await _known(conn, osm_id, household)
        if not out:
            raise error(404, "not_found")
        out = await _with_closed(conn, out, None, out["website"] or None)
    out["address"] = await geocode.address_at(out["lat"], out["lon"]) or out["city"]
    return out


@router.post("/known/{kind}/{number}/site")
async def read_known_site(kind: Literal["node", "way", "relation"], number: Annotated[int, Path(ge=1, lt=10**19)],
                          household: CurrentHousehold):
    async with household.tx() as conn:
        row = await conn.fetchrow("SELECT website FROM osm_place WHERE id = $1", f"{kind}/{number}")
        if not row:
            raise error(404, "not_found")
        due = await site_checks.due(conn, row["website"])
    return {"read": due and await site_checks.check(row["website"])}


class LinkBody(BaseModel):
    url: Url


@router.post("/link")
async def read_link(body: LinkBody, household: CurrentHousehold):
    """Turn a map link, or a restaurant's own site, into a draft. Nothing is saved."""
    key = str(household.account.id)
    if import_limit.blocked(key):
        raise error(429, "too_many_imports")
    import_limit.hit(key)
    url, found, title = body.url, place_links.parse(body.url), ""
    try:
        if place_links.is_map(url):
            if not found:
                url = await follow(url, lambda u: bool(place_links.parse(u)))
                found = place_links.parse(url)
        else:
            page, url = await fetch_page(url)
            title = place_links.page_title(page)
    except FetchError:
        raise error(422, "import_unreachable") from None

    async with household.tx() as conn:
        known = None
        if "osm_id" in found:
            known = await _known(conn, found["osm_id"], household)
        elif "lat" in found and "name" in found:
            if near := await osm.match(conn, found["name"], found["lat"], found["lon"]):
                known = await _known(conn, near["osm_id"], household)
        elif not place_links.is_map(url) and (site := place_links.site(url)):
            same = await conn.fetch(
                "SELECT id FROM osm_place WHERE website ~* ('^https?://(www\\.)?' || $1 || '(/|$)') LIMIT 2",
                site.replace(".", "\\."))
            if len(same) == 1:  # a chain's site says nothing about which one
                known = await _known(conn, same[0]["id"], household)
    draft = {"name": found.get("name") or title, "lat": found.get("lat"), "lon": found.get("lon"), **(known or {})}
    for inner in ("closed_days", "announced", "site"):
        draft.pop(inner, None)
    if not draft["name"] and draft["lat"] is None:
        raise error(422, "link_no_place")
    draft["address"] = await geocode.address_at(draft["lat"], draft["lon"]) if draft["lat"] is not None else ""
    draft["source_url"] = None if known and place_links.is_map(body.url) else body.url
    return draft


@router.get("/address")
async def address(household: CurrentHousehold, lat: Latitude, lon: Longitude):
    return {"address": await geocode.address_at(lat, lon)}


# ------------------------------------------------------------------ imports


@router.post("/import/read")
async def read_export(files: list[UploadFile], household: CurrentHousehold,
                      lat: Latitude | None = None, lon: Longitude | None = None):
    """Read Google or Mapstr files into a list to review. Nothing is saved.

    Google's lists hold no position. A place is then found by its name: when several places
    in France have it, the nearest to (lat, lon), and only within 50 km.
    """
    uploads = [(f.filename or "", await f.read(place_import.MAX_BYTES + 1)) for f in files[:50]]
    if sum(len(data) for _, data in uploads) > place_import.MAX_BYTES:
        raise error(413, "file_too_large")
    try:
        items = await run_in_threadpool(place_import.read, uploads)
    except place_import.Unreadable:
        raise error(422, "import_file_unreadable") from None
    if not items:
        raise error(422, "import_file_empty")

    # An address without a position: Mapstr's CSV alone.
    limit = asyncio.Semaphore(8)

    async def locate(item):
        async with limit:
            found = await geocode.search(item["address"], 1)
        if found and found[0]["score"] >= 0.6:
            item["lat"], item["lon"] = found[0]["lat"], found[0]["lon"]
    await asyncio.gather(*(locate(i) for i in [i for i in items if i["lat"] is None and i["address"]][:500]))

    async with household.tx() as conn:
        by_name: dict[str, list] = {}
        missing = [names.plain(i["name"]) for i in items if i["lat"] is None]
        for row in await conn.fetch(
            f"SELECT {osm.FIELDS}, o.search, CASE WHEN $1::float8 IS NOT NULL THEN {osm.DISTANCE} END AS distance "
            "FROM osm_place o WHERE o.search = ANY($3) ORDER BY distance", lat, lon, missing):
            by_name.setdefault(row["search"], []).append(row)
        for item in items:
            known = None
            if item["lat"] is not None:
                known = await osm.match(conn, item["name"], item["lat"], item["lon"])
            elif same := by_name.get(names.plain(item["name"])):
                near = same[0]["distance"] is not None and same[0]["distance"] <= 50_000
                known = dict(same[0]) if near or len(same) == 1 else None
                if known:
                    item["guessed"] = True  # by name alone: the person must look at it
            if known:
                item.update({k: known[k] for k in ("osm_id", "lat", "lon", "cuisine", "phone", "opening_hours",
                                                   "siret", "city")}, website=known["website"] or None)
            item["exists"] = await _already_here(conn, household, item)
    return items


async def _already_here(conn: asyncpg.Connection, household: Household, p: dict) -> bool:
    """So importing the same file twice adds nothing."""
    if p.get("osm_id") and await conn.fetchval(
        "SELECT 1 FROM place WHERE household_id = $1 AND osm_id = $2", household.id, p["osm_id"]):
        return True
    return bool(await conn.fetchval(
        "SELECT 1 FROM place WHERE household_id = $1 AND lower(name) = lower($2) AND "
        "(source_url = $3 OR (lat IS NULL AND $4::float8 IS NULL) OR "
        " (abs(lat - $4) < 0.002 AND abs(lon - $5) < 0.003)) LIMIT 1",
        household.id, p["name"], p.get("source_url"), p.get("lat"), p.get("lon")))


class ImportPlaces(BaseModel):
    places: Annotated[list[PlaceBody], Field(min_length=1, max_length=place_import.MAX_PLACES)]


@router.post("/import", status_code=201)
async def import_places(body: ImportPlaces, household: CurrentHousehold):
    added = 0
    async with household.tx() as conn:
        for place in body.places:
            if await _already_here(conn, household, place.model_dump()):
                continue
            added += await conn.fetchval(
                f"WITH made AS ({INSERT} ON CONFLICT DO NOTHING RETURNING 1) SELECT count(*) FROM made",
                household.id, household.account.id, *_values(place))
    return {"added": added, "skipped": len(body.places) - added}


# ---------------------------------------------------------------- one place


@router.get("/{place_id}")
async def get_place(place_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        row = await conn.fetchrow(
            SELECT.format(more=", p.notes, p.phone, p.website, p.source_url, p.siret, place_site(p.website, p.osm_id) AS site_url" + closures.FIELDS) + "WHERE p.id = $2",
            household.id, place_id)
        if not row:
            raise error(404, "not_found")
        # A wrong choice made by hand shows up as a closure: it can be made again.
        known = row["business"] == "open" or row["business"] == "closed" and row["osm_id"] is not None
        row = await closures.tell(conn, row)
        visits = await conn.fetch(
            "SELECT id, visited_on, people, total::float8, notes FROM visit WHERE place_id = $1 "
            "ORDER BY visited_on DESC, id", place_id)
        dishes = await conn.fetch(
            "SELECT d.id, d.visit_id, d.name, d.rating, d.price::float8, d.photo_id, d.recipe_id, r.title AS recipe "
            "FROM dish d LEFT JOIN recipe r ON r.id = d.recipe_id WHERE d.visit_id = ANY($1) ORDER BY d.position", [v["id"] for v in visits])
        tasted = await conn.fetch(
            "SELECT d.id, d.name, d.rating, d.notes, d.recipe_id, r.title AS recipe "
            "FROM dish d LEFT JOIN recipe r ON r.id = d.recipe_id WHERE d.place_id = $1 ORDER BY lower(d.name), d.id", place_id)
        out = await _with_closed(conn, dict(row), place_id, row["site_url"])
    out.pop("site_url")
    # Can be asked for by hand: nothing in the register is linked to this place yet.
    out["can_check"] = bool(settings.business_url) and not known and row["lat"] is not None and not row["shared_by"]
    out["dishes"] = [dict(d) for d in tasted]
    out["visits"] = [
        {**dict(v), "dishes": [{k: d[k] for k in ("id", "name", "rating", "price", "photo_id", "recipe_id", "recipe")}
                               for d in dishes if d["visit_id"] == v["id"]]}
        for v in visits]
    return out


@router.put("/{place_id}", status_code=204)
async def update_place(place_id: UUID, body: PlaceBody, household: CurrentHousehold):
    sets = ", ".join(f"{c} = ${n}" for n, c in enumerate(COLUMNS, 3))
    try:
        async with household.tx() as conn:
            done = await conn.fetchval(
                f"UPDATE place SET {sets}, updated_at = now() WHERE id = $1 AND household_id = $2 RETURNING id",
                place_id, household.id, *_values(body))
    except asyncpg.UniqueViolationError:
        raise error(409, "place_exists") from None
    if not done:
        raise error(404, "not_found")


class Opinion(BaseModel):
    rating: Rating | None = None
    notes: Annotated[str, Field(max_length=20000)] | None = None


@router.patch("/{place_id}/opinion", status_code=204)
async def give_opinion(place_id: UUID, body: Opinion, household: CurrentHousehold):
    """Only what is sent changes. A score says that someone went there."""
    async with household.tx() as conn:
        done = await conn.fetchval(
            "UPDATE place SET rating = CASE WHEN $3 THEN $4 ELSE rating END, notes = coalesce($5, notes), "
            "status = CASE WHEN $4::float8 IS NULL THEN status ELSE 'visited' END, updated_at = now() "
            "WHERE id = $1 AND household_id = $2 RETURNING id",
            place_id, household.id, "rating" in body.model_fields_set, body.rating, body.notes)
    if not done:
        raise error(404, "not_found")


class Tasted(BaseModel):
    name: Name
    rating: Rating | None = None
    notes: text(2000) = ""


@router.post("/{place_id}/dishes", status_code=201)
async def add_dish(place_id: UUID, body: Tasted, household: CurrentHousehold):
    async with household.tx() as conn:
        if not await conn.fetchval("UPDATE place SET status = 'visited' WHERE id = $1 AND household_id = $2 RETURNING id",
                                   place_id, household.id):
            raise error(404, "not_found")
        if await conn.fetchval("SELECT count(*) FROM dish WHERE place_id = $1", place_id) >= 200:
            raise error(409, "too_many_dishes")
        return {"id": await conn.fetchval(
            "INSERT INTO dish (household_id, place_id, position, name, rating, notes) VALUES ($1, $2, 0, $3, $4, $5) RETURNING id",
            household.id, place_id, body.name, body.rating, body.notes)}


@router.put("/{place_id}/dishes/{dish_id}", status_code=204)
async def update_dish(place_id: UUID, dish_id: UUID, body: Tasted, household: CurrentHousehold):
    async with household.tx() as conn:
        if not await conn.fetchval(
            "UPDATE dish SET name = $4, rating = $5, notes = $6 WHERE id = $1 AND place_id = $2 AND household_id = $3 RETURNING id",
            dish_id, place_id, household.id, body.name, body.rating, body.notes):
            raise error(404, "not_found")


@router.delete("/{place_id}/dishes/{dish_id}", status_code=204)
async def delete_dish(place_id: UUID, dish_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        if not await conn.fetchval("DELETE FROM dish WHERE id = $1 AND place_id = $2 AND household_id = $3 RETURNING id",
                                   dish_id, place_id, household.id):
            raise error(404, "not_found")


@router.delete("/{place_id}", status_code=204)
async def delete_place(place_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval("DELETE FROM place WHERE id = $1 AND household_id = $2 RETURNING id",
                                   place_id, household.id)
    if not done:
        raise error(404, "not_found")


@router.post("/{place_id}/copy", status_code=201)
async def copy_place(place_id: UUID, household: CurrentHousehold):
    """Keep our own version of a place we can see. The other household's opinion stays theirs."""
    facts = "osm_id, name, lat, lon, address, cuisine, phone, website, opening_hours, siret"
    try:
        async with household.tx() as conn:
            new_id = await conn.fetchval(
                f"INSERT INTO place (household_id, created_by, {facts}) SELECT $2, $3, {facts} "
                "FROM place WHERE id = $1 RETURNING id", place_id, household.id, household.account.id)
    except asyncpg.UniqueViolationError:
        raise error(409, "place_exists") from None
    if not new_id:
        raise error(404, "not_found")
    return {"id": new_id}


class ClosedDays(BaseModel):
    first_day: date
    last_day: date

    @model_validator(mode="after")
    def in_reach(self):
        """Past ones too: they tell when it may close again."""
        today = date.today()
        if not self.first_day <= self.last_day <= self.first_day + timedelta(days=366):
            raise ValueError("the last day comes after the first, within a year")
        if self.first_day < today - timedelta(days=1096) or self.first_day > today + timedelta(days=731):
            raise ValueError("three years back, two years ahead")
        return self


async def _public_id(conn: asyncpg.Connection, place_id: UUID) -> tuple[str | None, UUID | None]:
    """Where the closed days of a place we see are kept: on the public place when there is one."""
    row = await conn.fetchrow("SELECT osm_id FROM place WHERE id = $1", place_id)
    if not row:
        raise error(404, "not_found")
    return (row["osm_id"], None) if row["osm_id"] else (None, place_id)


@router.post("/{place_id}/closed-days", status_code=204)
async def add_closed_days(place_id: UUID, body: ClosedDays, household: CurrentHousehold):
    """Seen by every household when the place is on OpenStreetMap, without saying who wrote it."""
    async with household.tx() as conn:
        osm_id, own_id = await _public_id(conn, place_id)
        await conn.execute("DELETE FROM closed_days WHERE (osm_id = $1 OR place_id = $2) AND last_day < current_date - 3650",
                           osm_id, own_id)
        count = await conn.fetchrow("SELECT count(*) AS total, count(*) FILTER (WHERE last_day >= current_date) AS ahead "
                                    "FROM closed_days WHERE osm_id = $1 OR place_id = $2", osm_id, own_id)
        if count["ahead"] >= 30 or count["total"] >= 200:
            raise error(409, "too_many_closed_days")
        await conn.execute("INSERT INTO closed_days (osm_id, place_id, first_day, last_day) VALUES ($1, $2, $3, $4) "
                           "ON CONFLICT DO NOTHING", osm_id, own_id, body.first_day, body.last_day)


@router.delete("/{place_id}/closed-days/{closed_id}", status_code=204)
async def delete_closed_days(place_id: UUID, closed_id: UUID, household: CurrentHousehold):
    """Anyone who has the place can correct a mistake, whoever made it."""
    async with household.tx() as conn:
        osm_id, _ = await _public_id(conn, place_id)
        if not await conn.fetchval("DELETE FROM closed_days WHERE id = $1 AND (osm_id = $2 OR place_id = $3) RETURNING id",
                                   closed_id, osm_id, place_id):
            raise error(404, "not_found")


@router.post("/{place_id}/site")
async def read_site(place_id: UUID, household: CurrentHousehold):
    """Read its website now. Once a day at most, whoever asks."""
    async with household.tx() as conn:
        row = await conn.fetchrow("SELECT place_site(website, osm_id) AS url FROM place WHERE id = $1", place_id)
        if not row:
            raise error(404, "not_found")
        due = await site_checks.due(conn, row["url"])
    return {"read": due and await site_checks.check(row["url"])}


@router.delete("/{place_id}/site-notices/{notice_id}", status_code=204)
async def dismiss_notice(place_id: UUID, notice_id: UUID, household: CurrentHousehold):
    """Misread, or no longer true: gone for everyone."""
    async with household.tx() as conn:
        if not await conn.fetchval("UPDATE site_notice n SET dismissed = true FROM place p WHERE n.id = $1 AND p.id = $2 "
                                   "AND n.url = place_site(p.website, p.osm_id) RETURNING n.id", notice_id, place_id):
            raise error(404, "not_found")


class Seen(BaseModel):
    key: text(100, 1)


@router.put("/{place_id}/alert", status_code=204)
async def answer_alert(place_id: UUID, body: Seen, household: CurrentHousehold):
    """"It is still open": this alert is not shown again. A later one will be."""
    async with household.tx() as conn:
        if not await conn.fetchval("UPDATE place SET alert_seen = $3 WHERE id = $1 AND household_id = $2 RETURNING id",
                                   place_id, household.id, body.key):
            raise error(404, "not_found")


@router.get("/{place_id}/business")
async def find_business(place_id: UUID, household: CurrentHousehold):
    """The establishments around a place, for the person to say which one it is."""
    async with household.tx() as conn:
        place = await conn.fetchrow("SELECT name, lat, lon FROM place WHERE id = $1 AND household_id = $2",
                                    place_id, household.id)
    if not place:
        raise error(404, "not_found")
    found = await closures.around(place["name"], place["lat"], place["lon"]) if place["lat"] is not None else []
    if found is None:
        raise error(424, "register_unreachable")
    return found


class Siret(BaseModel):
    siret: Annotated[str, Field(pattern=r"^\d{14}$")]


@router.put("/{place_id}/business", status_code=204)
async def choose_business(place_id: UUID, body: Siret, household: CurrentHousehold):
    async with household.tx() as conn:
        if not await conn.fetchval("UPDATE place SET siret = $3 WHERE id = $1 AND household_id = $2 RETURNING id",
                                   place_id, household.id, body.siret):
            raise error(404, "not_found")
    await closures.check(body.siret)


@router.get("/{place_id}/shares")
async def list_place_shares(place_id: UUID, household: CurrentHousehold):
    return await sharing.shares("place", place_id, household)


@router.put("/{place_id}/shares/{other_id}", status_code=204)
async def share_place(place_id: UUID, other_id: UUID, household: CurrentHousehold):
    await sharing.share("place", place_id, other_id, household)


@router.delete("/{place_id}/shares/{other_id}", status_code=204)
async def unshare_place(place_id: UUID, other_id: UUID, household: CurrentHousehold):
    await sharing.unshare("place", place_id, other_id, household)


# ------------------------------------------------------------------- visits


class Dish(BaseModel):
    name: Name
    rating: Rating | None = None
    price: Money | None = None
    photo_id: UUID | None = None
    recipe_id: UUID | None = None  # our recipe for it


class VisitBody(BaseModel):
    visited_on: date
    people: Annotated[list[text(80, 1)], Field(max_length=50)] = []
    total: Money | None = None
    notes: Annotated[str, Field(max_length=5000)] = ""
    dishes: Annotated[list[Dish], Field(max_length=50)] = []


async def _write_dishes(conn: asyncpg.Connection, visit_id: UUID, body: VisitBody, household: Household) -> None:
    await conn.execute("DELETE FROM dish WHERE visit_id = $1 AND household_id = $2", visit_id, household.id)
    await conn.executemany(
        "INSERT INTO dish (household_id, visit_id, position, name, rating, price, photo_id, recipe_id) "
        "VALUES ($1, $2, $3, $4, $5, $6::float8, $7, $8)",
        [(household.id, visit_id, n, d.name, d.rating, d.price, d.photo_id, d.recipe_id) for n, d in enumerate(body.dishes)])


@router.post("/{place_id}/visits", status_code=201)
async def add_visit(place_id: UUID, body: VisitBody, household: CurrentHousehold):
    try:
        async with household.tx() as conn:
            done = await conn.fetchval(
                "UPDATE place SET status = 'visited' WHERE id = $1 AND household_id = $2 RETURNING id",
                place_id, household.id)
            if not done:
                raise error(404, "not_found")
            visit_id = await conn.fetchval(
                "INSERT INTO visit (household_id, place_id, visited_on, people, total, notes) "
                "VALUES ($1, $2, $3, $4, $5::float8, $6) RETURNING id",
                household.id, place_id, body.visited_on, body.people, body.total, body.notes)
            await _write_dishes(conn, visit_id, body, household)
    except asyncpg.ForeignKeyViolationError:
        raise error(404, "not_found") from None  # a photo that is not ours
    return {"id": visit_id}


@visit_router.put("/{visit_id}", status_code=204)
async def update_visit(visit_id: UUID, body: VisitBody, household: CurrentHousehold):
    try:
        async with household.tx() as conn:
            done = await conn.fetchval(
                "UPDATE visit SET visited_on = $3, people = $4, total = $5::float8, notes = $6 "
                "WHERE id = $1 AND household_id = $2 RETURNING id",
                visit_id, household.id, body.visited_on, body.people, body.total, body.notes)
            if not done:
                raise error(404, "not_found")
            await _write_dishes(conn, visit_id, body, household)
    except asyncpg.ForeignKeyViolationError:
        raise error(404, "not_found") from None


@visit_router.delete("/{visit_id}", status_code=204)
async def delete_visit(visit_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        done = await conn.fetchval("DELETE FROM visit WHERE id = $1 AND household_id = $2 RETURNING id",
                                   visit_id, household.id)
    if not done:
        raise error(404, "not_found")


class DishRecipe(BaseModel):
    recipe_id: UUID | None


@visit_router.put("/{visit_id}/dishes/{dish_id}/recipe", status_code=204)
async def link_recipe(visit_id: UUID, dish_id: UUID, body: DishRecipe, household: CurrentHousehold):
    await _link(dish_id, "visit_id", visit_id, body, household)


@router.put("/{place_id}/dishes/{dish_id}/recipe", status_code=204)
async def link_place_recipe(place_id: UUID, dish_id: UUID, body: DishRecipe, household: CurrentHousehold):
    await _link(dish_id, "place_id", place_id, body, household)


async def _link(dish_id: UUID, column: Literal["visit_id", "place_id"], parent: UUID, body: DishRecipe, household: Household) -> None:
    """"Cook that dish": our recipe for something eaten outside."""
    try:
        async with household.tx() as conn:
            done = await conn.fetchval(
                f"UPDATE dish SET recipe_id = $4 WHERE id = $1 AND {column} = $2 AND household_id = $3 RETURNING id",
                dish_id, parent, household.id, body.recipe_id)
    except asyncpg.ForeignKeyViolationError:
        done = None  # a recipe that is not ours
    if not done:
        raise error(404, "not_found")
