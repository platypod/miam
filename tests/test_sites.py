"""Reading the websites of restaurants, and where a household searches from."""

import time
from datetime import date, timedelta
from uuid import uuid4

import pytest

import db
import site_checks
import sites
from fetch import FetchError
from helpers import link, new_household, ok, sign_in
from test_closed_days import two  # noqa: F401

TODAY = date(2026, 12, 31)
URL = "https://petit-zinc.example/"


def notices(text, today=TODAY):
    return [(str(n.first_day), str(n.last_day)) for n in sites.read([f"<p>{text}</p>"], today).notices]


@pytest.mark.parametrize("text, expected", [
    ("Fermé du 3 au 9 janvier 2027 inclus", [("2027-01-03", "2027-01-09")]),
    ("Congés du 25/12 soir au 05 /01 inclus", [("2026-12-25", "2027-01-05")]),
    ("Nous serons en congés. Reprise le 19 janvier.", [("2026-12-31", "2027-01-18")]),
    ("Fermé jusqu'à fin avril 2027", [("2026-12-31", "2027-04-30")]),
    ("Congés annuels<br>du 1er janvier 2027<br>au 14 janvier 2027", [("2027-01-01", "2027-01-14")]),
    ("Le restaurant est fermé en janvier.", [("2027-01-01", "2027-01-31")]),
    # Over, or not about being closed.
    ("Le restaurant sera fermé du 19 au 26 octobre", []),
    ("Fermé du 3 au 9 août 2026", []),
    ("Ouvert du 3 au 9 janvier 2027", []),
    ("Fermé le dimanche", []),
])
def test_closures(text, expected):
    assert notices(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Du mardi au samedi<br>Midi : 12h00 – 13h45<br>Soir : 19h30 – 21h45", "Mo off; Tu-Sa 12:00-13:45,19:30-21:45; Su off"),
    ("Tous les jours de 11h00 à 15h00 et de 18h00 à 23h00", "Mo-Su 11:00-15:00,18:00-23:00"),
    ("Lundi au samedi - 8h30 à 18h00", "Mo-Sa 08:30-18:00; Su off"),
    ("Bienvenue au restaurant", ""),
    ("Tous les jours de 12h à 14h30 et de 18h30 à 23h<br>Ouvert tous les jours, excepté le lundi midi", ""),
])
def test_usual_hours(text, expected):
    assert sites.read([f"<p>{text}</p>"], TODAY).hours == expected


def test_given_as_data():
    page = """<script type="application/ld+json">{"@type": "Restaurant", "openingHoursSpecification": [
      {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "opens": "12:00", "closes": "14:00"},
      {"@type": "OpeningHoursSpecification", "validFrom": "2027-01-02", "validThrough": "2027-01-05", "opens": "00:00", "closes": "00:00"}]}</script>"""
    got = sites.read([page], TODAY)
    assert "Tu-Sa 12:00-14:00" in got.hours
    assert [(str(n.first_day), str(n.last_day), n.sure) for n in got.notices] == [("2027-01-02", "2027-01-05", True)]


async def test_a_page_made_to_hang_is_stopped(monkeypatch):
    real = site_checks.asyncio.timeout
    monkeypatch.setattr(site_checks.asyncio, "timeout", lambda _: real(1.5))
    began = time.monotonic()
    try:
        await site_checks._apart({"pages": ["<p>lundi " + "12h " * 300_000], "today": str(TODAY)})
    except TimeoutError:
        pass
    assert time.monotonic() - began < 6


@pytest.mark.parametrize("url, expected", [
    (URL, True), ("petit-zinc.example", True), ("https://www.facebook.com/zinc", False), ("https://fr-fr.facebook.com/zinc", False),
    ("", False), (None, False), ("https://[bad", False), ("http://localhost/", False)])
def test_which_sites(monkeypatch, url, expected):
    monkeypatch.setattr(site_checks, "settings", type("S", (), {"read_sites": True}))
    assert site_checks.readable(url) is expected


@pytest.fixture
async def site(two, owner, monkeypatch):  # noqa: F811
    """The restaurant of both households has a website, which says what `page` holds."""
    monkeypatch.setattr(site_checks, "settings", type("S", (), {"read_sites": True}))
    monkeypatch.setattr(site_checks, "PAUSE", 0)
    page = {"text": "", "down": False, "asked": []}

    async def fetch(url):
        if url.endswith("robots.txt"):
            raise FetchError("fetch_failed")
        page["asked"].append(url)
        if page["down"]:
            raise FetchError("fetch_failed")
        return page["text"], url
    monkeypatch.setattr(site_checks, "fetch_page", fetch)
    await owner.execute("UPDATE osm_place SET website = $1, opening_hours = '' WHERE id = 'node/1'", URL)
    yield two, page
    await owner.execute("DELETE FROM site")


def said(day):
    return day.strftime("%d/%m/%Y")


async def test_announced_then_confirmed(site, owner):
    ((ana, a, pa, _), (ben, b, pb, _)), page = site
    today = date.today()
    page["text"] = f"<p>Fermé du {said(today)} au {said(today + timedelta(days=5))}</p><p>Tous les jours de 11h à 22h</p>"
    seen = await ok(ana.get(f"{a}/places/{pa}"))
    assert seen["site_due"] and not seen["site_notices"] and seen["open"] is None
    assert (await ok(ana.post(f"{a}/places/{pa}/site"))) == {"read": True}
    assert (await ok(ben.post(f"{b}/places/known/node/1/site"))) == {"read": False}  # once a day
    assert page["asked"] == [URL]

    # Told to everyone, but only told.
    seen = await ok(ben.get(f"{b}/places/{pb}"))
    notice = seen["site_notices"][0]
    assert notice["last_day"] == str(today + timedelta(days=5)) and not notice["sure"] and "Fermé du" in notice["quote"]
    assert seen["announced"] and not seen["site_due"] and not seen["closed_days"]
    listed = (await ok(ben.get(f"{b}/places")))[0]
    assert listed["announced"] and "site" not in listed

    await ok(ben.post(f"{b}/places/{pb}/closed-days", json={"first_day": notice["first_day"], "last_day": notice["last_day"]}))
    seen = await ok(ana.get(f"{a}/places/{pa}"))
    assert seen["open"] is False and not seen["announced"] and not seen["site_notices"]


async def test_dismissed_for_good(site, owner):
    ((ana, a, pa, _), (ben, b, pb, _)), page = site
    today = date.today()
    page["text"] = f"<p>Fermé jusqu'au {said(today + timedelta(days=9))} inclus</p>"
    assert await site_checks.check(URL)
    notice = (await ok(ana.get(f"{a}/places/{pa}")))["site_notices"][0]["id"]
    await ok(ana.delete(f"{a}/places/{pa}/site-notices/{notice}"))
    assert not (await ok(ben.get(f"{b}/places/{pb}")))["site_notices"]
    # "Until the 9th" starts a day later tomorrow. It must not come back.
    await owner.execute("UPDATE site_notice SET first_day = first_day - 1")
    assert await site_checks.check(URL)
    assert await owner.fetchval("SELECT count(*) FROM site_notice") == 1
    assert not (await ok(ana.get(f"{a}/places/{pa}")))["site_notices"]


async def test_no_longer_announced_and_out_of_reach(site, owner):
    ((ana, a, pa, _), _), page = site
    page["text"] = f"<p>Fermé jusqu'au {said(date.today() + timedelta(days=9))} inclus</p>"
    await site_checks.check(URL)
    page["down"] = True
    assert not await site_checks.check(URL)
    assert (await ok(ana.get(f"{a}/places/{pa}")))["site_notices"]  # what we knew stays
    page.update(down=False, text="<p>Bonjour</p>")
    await site_checks.check(URL)
    assert not (await ok(ana.get(f"{a}/places/{pa}")))["site_notices"]


async def test_the_weekly_round(site, owner):
    _, page = site
    await site_checks.check_all()
    assert page["asked"].count(URL) == 1  # the same place in two households
    await site_checks.check_all()
    assert page["asked"].count(URL) == 1
    await owner.execute("UPDATE site SET checked_at = now() - interval '8 days'")
    await site_checks.check_all()
    assert page["asked"].count(URL) == 2
    async with db.tx(uuid4()) as conn:  # nobody in particular
        assert await conn.fetch("SELECT sites_to_check()") == []


async def test_their_hours_only_fill_a_gap(site, owner):
    ((ana, a, pa, _), _), page = site
    page["text"] = "<p>Tous les jours de 11h à 22h</p>"
    await site_checks.check(URL)
    seen = await ok(ana.get(f"{a}/places/{pa}"))
    assert seen["site_hours"] and seen["open"] is not None and seen["opening_hours"] == ""
    await owner.execute("UPDATE osm_place SET opening_hours = 'Mo-Su off' WHERE id = 'node/1'")
    seen = await ok(ana.get(f"{a}/places/{pa}"))
    assert not seen["site_hours"] and seen["open"] is False


async def test_household_address(app, provider, owner):
    ana, ben = await sign_in(app, provider, "ana"), await sign_in(app, provider, "ben")
    a, b = await new_household(ana, "Ana"), await new_household(ben, "Ben")
    await link(ana, a, ben, b)
    assert (await ok(ana.get("/api/households")))[0]["home"] is None
    await ok(ana.put(f"/api/h/{a}/home", json={"lat": 49.443210, "lon": 1.099876, "label": "Rouen"}))
    assert (await ok(ana.get("/api/households")))[0]["home"] == {"lat": 49.443, "lon": 1.1, "label": "Rouen"}
    # A linked household knows our name, never where we live.
    assert "Rouen" not in (await ben.get("/api/households")).text + (await ben.get(f"/api/h/{b}/links")).text
    async with db.tx(uuid4()) as conn:
        assert await conn.fetchval("SELECT count(*) FROM household_home") == 0
    await ok(ana.put(f"/api/h/{a}/home", json={"lat": 45.76, "lon": 4.835}))  # from the phone: no name
    assert (await ok(ana.get("/api/households")))[0]["home"]["label"]
    assert (await ana.put(f"/api/h/{a}/home", json={"lat": 95, "lon": 1, "label": "x"})).status_code == 422
    await ok(ana.delete(f"/api/h/{a}/home"))
    assert (await ok(ana.get("/api/households")))[0]["home"] is None
