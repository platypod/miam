"""Closed days typed by people, and personal preferences."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import asyncpg
import pytest

import db
import hours
import osm
from helpers import link, new_household, ok, sign_in
from test_places import KNOWN

LYON = (45.76, 4.835)
TODAY = date.today()


def day(n):
    return str(TODAY + timedelta(days=n))


@pytest.fixture
async def two(app, provider, owner, tmp_path):
    """Two households that do not know each other, with the same restaurant."""
    (tmp_path / "places.csv").write_text(KNOWN, encoding="utf-8-sig")
    await osm.load(tmp_path / "places.csv")
    out = []
    for name in ("ana", "ben"):
        browser = await sign_in(app, provider, name)
        home = await new_household(browser, name)
        url = f"/api/h/{home}"
        place = (await ok(browser.post(f"{url}/places", json={
            "name": "Le Petit Zinc", "osm_id": "node/1", "lat": LYON[0], "lon": LYON[1]})))["id"]
        out.append((browser, url, place, home))
    yield out
    await owner.execute("DELETE FROM closed_days")


def test_hours_know_closed_days():
    noon, night = datetime(2026, 7, 14, 10, tzinfo=UTC), datetime(2026, 7, 15, 0, 30, tzinfo=UTC)
    fourteenth = [[date(2026, 7, 14), date(2026, 7, 14)]]
    text = "Mo-Su 12:00-03:00"
    assert hours.is_open(text, *LYON, noon) and not hours.is_open(text, *LYON, noon, fourteenth)
    # 2:30 in the morning still belongs to the evening before.
    assert hours.is_open(text, *LYON, night) and not hours.is_open(text, *LYON, night, fourteenth)
    assert hours.is_open(text, *LYON, noon + timedelta(days=1), fourteenth)
    # Known to be closed, even when nothing else is known of the place.
    assert hours.is_open("", *LYON, noon, fourteenth) is False and hours.is_open("", None, None, noon, fourteenth) is False
    assert hours.is_open("", *LYON, noon + timedelta(days=1), fourteenth) is None
    week = hours.week(text, *LYON, noon - timedelta(days=1), fourteenth)
    assert [(d["exceptional"], bool(d["spans"])) for d in week[:3]] == [(False, True), (True, False), (False, True)]


async def test_everyone_sees_them_and_nobody_knows_from_whom(two):
    (ana, a, pa, _), (ben, b, pb, _) = two
    assert (await ok(ben.get(f"{b}/places")))[0]["open"] is True
    for _ in range(2):  # twice the same: once
        await ok(ana.post(f"{a}/places/{pa}/closed-days", json={"first_day": day(-1), "last_day": day(2)}))
    seen = await ok(ben.get(f"{b}/places/{pb}"))
    assert [set(c) for c in seen["closed_days"]] == [{"id", "first_day", "last_day"}]
    assert seen["open"] is False and [d["exceptional"] for d in seen["week"]][:2] == [True, True]
    listed = (await ok(ben.get(f"{b}/places")))[0]
    assert listed["open"] is False and "closed_days" not in listed
    at = {"lat": LYON[0], "lon": LYON[1]}
    found = {p["name"]: p["open"] for p in await ok(ben.get(f"{b}/places/discover", params=at))}
    assert found["Le Petit Zinc"] is False
    assert "Le Petit Zinc" not in {p["name"] for p in await ok(ben.get(f"{b}/places/discover", params={**at, "open_now": True}))}
    # Not suggested on those days, suggested after.
    for n, there in ((1, False), (5, True)):
        got = await ok(ben.post(f"{b}/tonight", json={"at": f"{day(n)}T20:00:00+02:00", "where": "out"}))
        assert ("Le Petit Zinc" in {o["title"] for o in got["options"]}) is there and got["removed"].get("closed", 0) == (not there)
    # Planned on a closed day: said so.
    entry = {"type": "plan.add", "meal": "dinner", "kind": "place", "place_id": pb, "title": "x"}
    state = await ok(ben.post(f"{b}/week/sync", json={"changes": [
        {**entry, "id": str(uuid4()), "entry": str(uuid4()), "day": day(n)} for n in (1, 5)]}))
    assert [e["closed"] for e in state["entries"]] == [True, False]
    # Anyone who has the place can correct it.
    await ok(ben.delete(f"{b}/places/{pb}/closed-days/{seen['closed_days'][0]['id']}"))
    assert (await ok(ana.get(f"{a}/places/{pa}")))["closed_days"] == []


async def test_a_place_typed_by_hand(two):
    """No public identity: seen by those who see the place, and by nobody else."""
    (ana, a, _, ha), (ben, b, pb, hb) = two
    place = (await ok(ana.post(f"{a}/places", json={"name": "Chez Mamie"})))["id"]
    await ok(ana.post(f"{a}/places/{place}/closed-days", json={"first_day": day(0), "last_day": day(1)}))
    closed = (await ok(ana.get(f"{a}/places/{place}")))["closed_days"][0]["id"]
    assert (await ben.delete(f"{b}/places/{pb}/closed-days/{closed}")).status_code == 404
    await link(ana, ha, ben, hb)
    await ok(ana.put(f"{a}/places/{place}/shares/{hb}"))
    assert (await ok(ben.get(f"{b}/places/{place}")))["closed_days"][0]["id"] == closed
    await ok(ana.delete(f"{a}/places/{place}"))


async def test_limits(two, owner):
    (ana, a, pa, _), (ben, _, _, hb) = two
    for first, last in ((2, 1), (-5, -3), (0, 400), (900, 901)):
        assert (await ana.post(f"{a}/places/{pa}/closed-days", json={"first_day": day(first), "last_day": day(last)})).status_code == 422
    for n in range(30):
        await ok(ana.post(f"{a}/places/{pa}/closed-days", json={"first_day": day(n), "last_day": day(n)}))
    assert (await ana.post(f"{a}/places/{pa}/closed-days", json={"first_day": day(40), "last_day": day(40)})).status_code == 409
    # PostgreSQL itself refuses to write on a place the household does not have.
    from uuid import UUID
    me = UUID((await ok(ben.get("/api/me")))["id"])
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        async with db.tx(me, UUID(hb)) as conn:
            await conn.execute("INSERT INTO closed_days (osm_id, first_day, last_day) VALUES ('node/2', current_date, current_date)")


async def test_preferences(two):
    (ana, *_), (ben, *_) = two
    before = await ok(ana.get("/api/me"))
    assert [before[k] for k in ("theme", "palette", "text_size", "start_page")] == ["auto", "orange", "normal", "tonight"]
    after = await ok(ana.patch("/api/me", json={"theme": "dark", "palette": "blue"}))
    assert after == {**before, "theme": "dark", "palette": "blue"} == await ok(ana.get("/api/me"))
    assert (await ok(ben.get("/api/me")))["theme"] == "auto"
    assert (await ana.patch("/api/me", json={"palette": "url(x)"})).status_code == 422
