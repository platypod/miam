"""Reads the websites of restaurants: every week for the saved ones, and when someone opens a place.

`sites.py` does the reading, in a process of its own: a page can be made to keep it busy forever.
Set READ_SITES=false to turn it off.
"""

import asyncio
import json
import logging
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import asyncpg

import db
from config import settings
from fetch import HEADERS, FetchError, fetch_page

log = logging.getLogger("miam.sites")
PAUSE = 2  # between two sites
AGAIN = "1 day"  # at most, when people open a place
_SOCIAL = re.compile(r"(?:^|\.)(?:facebook|instagram|tripadvisor|google|goo|linktr|ubereats|deliveroo|just-eat|thefork|lafourchette|"
                     r"tiktok|twitter|x|youtube|yelp|pagesjaunes|wa|bit)\.\w+$")
_slots = asyncio.Semaphore(3)
_running: set[str] = set()


def readable(url: str | None) -> bool:
    if not settings.read_sites or not url or len(url) > 2000:
        return False
    try:
        host = urlsplit(_whole(url)).hostname or ""
    except ValueError:
        return False
    return "." in host and not _SOCIAL.search(host)


def _whole(url: str) -> str:
    return url if re.match(r"(?i)https?://", url) else f"https://{url}"


async def _apart(asked: dict) -> dict | list:
    """sites.py in another process, without our secrets, stopped after a while."""
    process = await asyncio.create_subprocess_exec(
        sys.executable, str(Path(__file__).with_name("sites.py")), env={"PYTHONIOENCODING": "utf-8"},
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        async with asyncio.timeout(20):
            out, _ = await process.communicate(json.dumps(asked).encode())
        return json.loads(out)
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def _allowed(url: str) -> bool:
    """What the site asks of robots."""
    parts = urlsplit(url)
    try:
        rules, _ = await fetch_page(f"{parts.scheme}://{parts.netloc}/robots.txt")
    except FetchError:
        return True
    robots = RobotFileParser()
    robots.parse(rules[:100_000].splitlines())
    return robots.can_fetch("Miam", url)


async def _look(url: str) -> dict:
    url = _whole(url)
    if not await _allowed(url):
        raise FetchError("robots.txt")
    first, final = await fetch_page(url)
    pages = [first]
    for link in await _apart({"page": first, "url": final}):
        try:
            pages.append((await fetch_page(link))[0])
        except FetchError:
            continue
    return await _apart({"pages": pages, "today": str(date.today())})


async def _save(url: str, found: dict | None) -> None:
    async with db.system_tx() as conn:
        if found is None:
            await conn.execute("INSERT INTO site (url) VALUES ($1) ON CONFLICT (url) DO UPDATE SET checked_at = now()", url)
            return
        await conn.execute(
            "INSERT INTO site (url, hours, special, read_at) VALUES ($1, $2, $3, now()) ON CONFLICT (url) DO UPDATE "
            "SET hours = excluded.hours, special = excluded.special, read_at = now(), checked_at = now()",
            url, found["hours"][:1000], found["special"][:1000])
        known = await conn.fetch("SELECT id, first_day, last_day, quote FROM site_notice WHERE url = $1", url)
        kept = []
        for first, last, quote, sure in found["notices"][:20]:
            first, last = date.fromisoformat(first), date.fromisoformat(last)
            # "Fermé jusqu'au 8" starts today, every day: still the same notice.
            same = next((k["id"] for k in known if k["last_day"] == last and (k["first_day"] == first or k["quote"] == quote)), None)
            kept.append(same or await conn.fetchval(
                "INSERT INTO site_notice (url, first_day, last_day, quote, sure) VALUES ($1, $2, $3, $4, $5) "
                "ON CONFLICT (url, first_day, last_day) DO UPDATE SET quote = excluded.quote RETURNING id", url, first, last, quote[:400], sure))
        # No longer announced. What was sure and is over stays: it tells when to expect the next one.
        await conn.execute("DELETE FROM site_notice WHERE url = $1 AND NOT (id = ANY($2)) AND NOT (sure AND last_day < current_date)", url, kept)


async def check(url: str) -> bool:
    """Now. False when someone else is at it, or the site cannot be read."""
    if not readable(url) or url in _running:
        return False
    _running.add(url)
    try:
        async with _slots:
            try:
                found = await _look(url)
            except (FetchError, TimeoutError, ValueError, KeyError, OSError) as e:
                log.info("A restaurant's website was not read: %s", type(e).__name__)
                found = None
            await _save(url, found)
            return found is not None
    finally:
        _running.discard(url)


async def due(conn: asyncpg.Connection, url: str | None) -> bool:
    """Worth reading when people open the place."""
    return readable(url) and await conn.fetchval(
        f"SELECT NOT EXISTS (SELECT 1 FROM site WHERE url = $1 AND checked_at > now() - interval '{AGAIN}') "
        "AND (SELECT count(*) FROM osm_place WHERE website = $1) <= 1", url)


async def check_all() -> int:
    async with db.system_tx() as conn:
        urls = [r[0] for r in await conn.fetch("SELECT sites_to_check()")]
    read = 0
    for url in urls:
        if readable(url):
            read += await check(url)
            await asyncio.sleep(PAUSE)
    return read


async def keep_fresh() -> None:
    """Runs for as long as the app does."""
    while settings.read_sites:
        try:
            if count := await check_all():
                log.info("%d websites of restaurants read", count)
        except (asyncpg.PostgresError, OSError) as e:
            log.warning("Websites not read, will try again: %s", type(e).__name__)
        await asyncio.sleep(3600)
