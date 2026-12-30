"""Places that closed for good, according to the French company register.

A free public service without a key (7 requests per second at most). It only knows France, and
follows paperwork: an owner who sells has "closed" too. So we say "may have closed", and never
delete anything. Set BUSINESS_URL to an empty value to turn it off.
"""

import asyncio
import logging
import re
from datetime import date, timedelta

import asyncpg
import httpx

import db
import names
import osm
from config import settings

log = logging.getLogger("miam.closures")
PAUSE = 0.3  # between two questions
FOOD = {"section_activite_principale": "I"}  # hotels, cafés and restaurants

# For a query on place p, osm_place o. A place shown to be closed carries `alert`.
SIRET = "place_siret(p.siret, o.siret)"
FIELDS = (f", {SIRET} AS register, p.alert_seen, p.created_at, b.state AS business, b.closed_on, o.name AS osm_name, "
          "(p.osm_id IS NOT NULL AND o.id IS NULL AND EXISTS (SELECT 1 FROM reference_state WHERE name = 'osm_place')) AS gone")
JOIN = f" LEFT JOIN business b ON b.siret = {SIRET}"
_OURS = ("register", "alert_seen", "created_at", "business", "closed_on", "gone", "osm_name")
WAITING = timedelta(days=180)


async def tell(conn: asyncpg.Connection, row) -> dict:
    """The row with `alert` (null, closed, gone or renamed) and `waiting`: to try for more than six months."""
    out = dict(row)
    register, seen, since, state, closed_on, gone, osm_name = (out.pop(k) for k in _OURS)
    alert = None
    if state == "closed":
        alert = {"kind": "closed", "date": closed_on, "key": f"closed:{register}:{closed_on or ''}"}
    elif gone and state != "open":
        # Redrawn there under another number: still the same place.
        same = out["lat"] is not None and await osm.match(conn, out["name"], out["lat"], out["lon"])
        alert = None if same else {"kind": "gone", "date": None, "key": f"gone:{out['osm_id']}"}
    elif osm_name and not names.same_name(osm_name, out["name"]):
        alert = {"kind": "renamed", "date": None, "name": osm_name, "key": f"renamed:{osm_name}"[:100]}
    out["alert"] = alert if alert and alert["key"] != seen else None
    out["waiting"] = since.date() if out["status"] == "to_try" and since.date() < date.today() - WAITING else None
    return out


async def _ask(client: httpx.AsyncClient, path: str, **params) -> list[dict]:
    answer = await client.get(f"{settings.business_url}/{path}", params=params)
    answer.raise_for_status()
    return answer.json()["results"]


def _establishments(results: list[dict]) -> list[dict]:
    out = []
    for company in results:
        for e in company.get("matching_etablissements") or []:
            signs = e.get("liste_enseignes") or []
            closed = e.get("date_fermeture")
            out.append({"siret": e["siret"], "name": e.get("nom_commercial") or (signs[0] if signs else company["nom_complet"]),
                        "names": [*signs, e.get("nom_commercial") or "", company["nom_complet"]], "address": e.get("adresse") or "",
                        "state": {"A": "open", "F": "closed"}.get(e.get("etat_administratif"), "unknown"),
                        "closed_on": date.fromisoformat(closed) if closed else None})
    return out


async def _look_up(client: httpx.AsyncClient, siret: str) -> tuple[str, date | None]:
    found = next((e for e in _establishments(await _ask(client, "search", q=siret, per_page=1)) if e["siret"] == siret), None)
    # A reopened establishment may keep an old closing date.
    return (found["state"], found["closed_on"] if found["state"] == "closed" else None) if found else ("unknown", None)


_ERRORS = (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError)
SAVE = ("INSERT INTO business (siret, state, closed_on) VALUES ($1, $2, $3) "
        "ON CONFLICT (siret) DO UPDATE SET state = excluded.state, closed_on = excluded.closed_on, checked_at = now()")


async def check(siret: str) -> None:
    """Now, for a number someone just chose. A failure waits for the next round."""
    if not settings.business_url:
        return
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            found = await _look_up(client, siret)
        async with db.system_tx() as conn:
            await conn.execute(SAVE, siret, *found)
    except _ERRORS as e:
        log.warning("Company register not reached: %s", type(e).__name__)


async def check_all() -> int:
    """Every establishment not looked at for a week. Returns how many were."""
    async with db.system_tx() as conn:
        due = [r[0] for r in await conn.fetch("SELECT sirets_to_check()")]
    async with httpx.AsyncClient(timeout=20) as client:
        for siret in due:
            found = await _look_up(client, siret)
            async with db.system_tx() as conn:
                await conn.execute(SAVE, siret, *found)
            await asyncio.sleep(PAUSE)
    return len(due)


async def keep_fresh() -> None:
    """Runs for as long as the app does."""
    while settings.business_url:
        wait = 900
        try:
            if count := await check_all():
                log.info("%d establishments checked", count)
        except (*_ERRORS, asyncpg.PostgresError, OSError) as e:
            log.warning("Closures not checked, will try again: %s", type(e).__name__)
            wait = 6 * 3600
        await asyncio.sleep(wait)


async def around(name: str, lat: float, lon: float) -> list[dict] | None:
    """Establishments that could be this place, for someone to choose from. None: not reached."""
    if not settings.business_url:
        return None
    try:
        found = []
        async with httpx.AsyncClient(timeout=10) as client:
            for page in (1, 2, 3):
                some = await _ask(client, "near_point", lat=lat, long=lon, radius=0.1, per_page=25, page=page, **FOOD)
                found += _establishments(some)
                if len(some) < 25:
                    break
    except _ERRORS:
        return None
    recent = date.today() - timedelta(days=3 * 365)
    out = {}
    for e in found:
        if e["state"] == "closed" and (e["closed_on"] is None or e["closed_on"] < recent):
            continue
        e["same"] = any(names.same_name(n, name) for n in e.pop("names") if re.search(r"\w", n))
        out[e["siret"]] = e
    return sorted(out.values(), key=lambda e: (not e["same"], e["state"] != "open", e["name"]))[:12]
