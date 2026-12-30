"""Our own copy of OpenStreetMap's food places, refreshed every week.

The public OpenStreetMap servers are not meant to be an app's search engine, and their
rules forbid search-as-you-type. PLACES_URL is an export of all France (ODbL licence).
"""

import asyncio
import csv
import logging
import tempfile
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import asyncpg
import httpx

import db
import names
from config import settings

log = logging.getLogger("miam.osm")
EVERY = timedelta(days=7)
MAX_BYTES = 200_000_000
COLUMNS = ("id", "name", "search", "kind", "lat", "lon", "city", "cuisine", "vegetarian", "vegan",
           "takeaway", "opening_hours", "phone", "website", "siret")
_YES = {"yes": True, "only": True, "limited": True, "no": False}


def rows(file: Path) -> Iterator[tuple]:
    seen = set()
    csv.field_size_limit(1_000_000)
    with file.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            name = (r["name"] or r["brand"] or "").strip()[:200]
            key = f"{r['meta_osm_type']}/{r['meta_osm_id']}"
            try:
                lat, lon = (float(x) for x in r["meta_geo_point"].split(","))
            except ValueError:
                continue
            if not name or key in seen:
                continue
            seen.add(key)
            cuisine = [c.strip().lower() for c in r["cuisine"].replace(";", ",").split(",")]
            website = r["website"].split(";")[0].strip()
            if website and "://" not in website:
                website = f"https://{website}"
            if not website.lower().startswith(("http://", "https://")) or len(website) > 2000:
                website = ""
            yield (key, name, names.plain(name), r["type"] or "restaurant", lat, lon, r["meta_name_com"],
                   list(dict.fromkeys(c for c in cuisine if c))[:10], _YES.get(r["vegetarian"]),
                   _YES.get(r["vegan"]), _YES.get(r["takeaway"]), r["opening_hours"][:1000],
                   r["phone"].split(";")[0].strip()[:100], website, r["siret"].split(";")[0].strip()[:20])


async def load(file: Path) -> int:
    """Replace the whole table at once: readers see the old list until the new one is complete."""
    async with db.system_tx() as conn:
        before = await conn.fetchval("SELECT count(*) FROM osm_place")
        # COPY does not work on a table with row-level security.
        await conn.execute("CREATE TEMP TABLE incoming (LIKE osm_place) ON COMMIT DROP")
        await conn.copy_records_to_table("incoming", records=rows(file), columns=COLUMNS, timeout=600)
        count = await conn.fetchval("SELECT count(*) FROM incoming")
        if count == 0 or count < before / 2:
            raise ValueError(f"only {count} places, had {before}: keeping the current list")
        await conn.execute("DELETE FROM osm_place", timeout=600)
        await conn.execute("INSERT INTO osm_place SELECT * FROM incoming", timeout=600)
        await conn.execute(
            "INSERT INTO reference_state (name, refreshed_at, rows) VALUES ('osm_place', now(), $1) "
            "ON CONFLICT (name) DO UPDATE SET refreshed_at = now(), rows = excluded.rows", count)
    return count


async def refresh() -> int:
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "places.csv"
        size = 0
        async with httpx.AsyncClient(timeout=120, follow_redirects=True) as client:
            async with client.stream("GET", settings.places_url) as response:
                response.raise_for_status()
                with file.open("wb") as out:
                    async for chunk in response.aiter_bytes():
                        size += len(chunk)
                        if size > MAX_BYTES:
                            raise ValueError("the export is too large")
                        out.write(chunk)
        return await load(file)


async def keep_fresh() -> None:
    """Runs for as long as the app does."""
    while settings.places_url:
        wait = 3600
        try:
            async with db.system_tx() as conn:
                due = await conn.fetchval(
                    "SELECT coalesce(max(refreshed_at) < now() - $1::interval, true) "
                    "FROM reference_state WHERE name = 'osm_place'", EVERY)
            if due:
                log.info("Loading food places from OpenStreetMap")
                log.info("%d food places loaded", await refresh())
        except (httpx.HTTPError, asyncpg.PostgresError, OSError, ValueError, KeyError) as e:
            log.warning("Food places not refreshed, will try again: %s", e)
            wait = 6 * 3600
        await asyncio.sleep(wait)


FIELDS = ("o.id AS osm_id, o.name, o.kind, o.lat, o.lon, o.city, o.cuisine, o.vegetarian, o.vegan, "
          "o.takeaway, o.opening_hours, o.phone, o.website, o.siret")
# Metres between ($1, $2) and a place: exact enough at the scale of a city.
DISTANCE = ("(6371000 * 2 * asin(least(1, sqrt(power(sin(radians(o.lat - $1) / 2), 2) + cos(radians($1)) "
            "* cos(radians(o.lat)) * power(sin(radians(o.lon - $2) / 2), 2)))))")
# Uses the index; the exact distance is checked after.
NEAR = ("o.lat BETWEEN $1 - $3 / 111000.0 AND $1 + $3 / 111000.0 AND "
        "o.lon BETWEEN $2 - $3 / (111000.0 * greatest(cos(radians($1)), 0.01)) "
        "AND $2 + $3 / (111000.0 * greatest(cos(radians($1)), 0.01))")


async def match(conn: asyncpg.Connection, name: str, lat: float, lon: float, radius: float = 150) -> dict | None:
    """The known place with this name around a position."""
    found = await conn.fetch(
        f"SELECT {FIELDS} FROM osm_place o WHERE {NEAR} AND {DISTANCE} <= $3 ORDER BY {DISTANCE}",
        lat, lon, float(radius))
    return next((dict(r) for r in found if names.same_name(r["name"], name)), None)
