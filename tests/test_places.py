import io
import json
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pytest
from PIL import Image

import api.places
import hours
import names
import osm
import photos
import place_import
import place_links
from helpers import client, link, new_household, new_recipe, ok, picture, sign_in

HEADER = ("name;type;brand;cuisine;vegetarian;vegan;opening_hours;takeaway;siret;phone;website;"
          "meta_name_com;meta_geo_point;meta_osm_id;meta_osm_type\n")
KNOWN = HEADER + """\
Le Petit Zinc;restaurant;;french,regional;yes;;Mo-Su 00:00-24:00;;12345678900011;+33 4 00 00 00 01;www.petitzinc.example;Lyon;45.7600, 4.8350;1;node
Chez Paulette;restaurant;;french;;;Mo-Su off;;;;https://chaine.example/lyon;Lyon;45.7610, 4.8360;2;node
Chez Paulette;restaurant;;pizza;;yes;;;;;https://chaine.example/limoges;Limoges;45.8300, 1.2600;3;way
Bar Odéon;bar;;;;;;;;;;Marseille;43.2990, 5.3840;4;node
;fast_food;Burger Un;burger;no;no;n'importe quoi;yes;;;;Lyon;45.7700, 4.8500;5;node
;restaurant;;;;;;;;;;Lyon;45.7600, 4.8350;6;node
Le Petit Zinc;restaurant;;;;;;;;;;Lyon;45.7600, 4.8350;1;node
"""


@pytest.fixture(scope="module", autouse=True)
async def known(app, tmp_path_factory):
    file: Path = tmp_path_factory.mktemp("osm") / "places.csv"
    file.write_text(KNOWN, encoding="utf-8-sig")
    assert await osm.load(file) == 5  # neither the nameless one nor the duplicate
    return file


@pytest.fixture(scope="module")
async def eater(app, provider):
    browser = await sign_in(app, provider, "eater")
    home = await new_household(browser, "Gourmands")
    return browser, f"/api/h/{home}", home


async def test_broken_export_keeps_the_current_list(known, tmp_path):
    (tmp_path / "bad.csv").write_text(HEADER)
    with pytest.raises(ValueError, match="keeping the current list"):
        await osm.load(tmp_path / "bad.csv")
    assert await osm.load(known) == 5


async def test_discover(eater):
    browser, url, _ = eater
    at = {"lat": 45.76, "lon": 4.835, "radius": 500}

    async def names_of(**more):
        return [p["name"] for p in await ok(browser.get(f"{url}/places/discover", params={**at, **more}))]

    assert await names_of() == ["Le Petit Zinc", "Chez Paulette"]
    assert await names_of(radius=3000) == ["Le Petit Zinc", "Chez Paulette", "Burger Un"]
    assert await names_of(open_now=True) == ["Le Petit Zinc"]
    assert await names_of(cuisine="regional") == ["Le Petit Zinc"]
    assert await names_of(diet="vegetarian") == ["Le Petit Zinc"]
    assert await names_of(diet="vegan") == []
    assert await names_of(kind="bar") == []
    found = await ok(browser.get(f"{url}/places/discover", params={**at, "radius": 3000}))
    assert [p["open"] for p in found] == [True, False, None]  # unreadable hours are "unknown"
    assert 100 < found[1]["distance"] < 160


async def test_search_by_name_and_town(eater):
    browser, url, _ = eater

    async def search(q, **near):
        found = await ok(browser.get(f"{url}/places/search", params={"q": q, **near}))
        return [(p["name"], p["city"]) for p in found["places"]]

    assert await search("odeon") == [("Bar Odéon", "Marseille")]
    assert await search("paulette limoges") == [("Chez Paulette", "Limoges")]
    assert (await search("paulette", lat=45.76, lon=4.83))[0] == ("Chez Paulette", "Lyon")
    assert await search("lyon") == []  # a town alone is not a place
    assert await search("%_") == []


async def test_place_and_visits(eater):
    browser, url, _ = eater
    body = {"name": "Le Petit Zinc", "osm_id": "node/1", "lat": 45.76, "lon": 4.835, "tags": ["Bouchon"],
            "cuisine": ["french"], "opening_hours": "old"}
    place = (await ok(browser.post(f"{url}/places", json=body)))["id"]
    assert (await browser.post(f"{url}/places", json=body)).status_code == 409
    photo = (await ok(browser.post(f"{url}/photos", content=picture())))["id"]
    visit = {"visited_on": "2026-05-01", "people": ["Ana", "Bo"], "total": 45.9, "notes": "Bien",
             "dishes": [{"name": "Quenelle", "rating": 4.5, "price": 18.5, "photo_id": photo}, {"name": "Tarte"}]}
    visit_id = (await ok(browser.post(f"{url}/places/{place}/visits", json=visit)))["id"]
    got = await ok(browser.get(f"{url}/places/{place}"))
    assert (got["status"], got["open"], len(got["week"])) == ("visited", True, 7)
    assert got["opening_hours"] == "Mo-Su 00:00-24:00"  # the refreshed ones win
    assert all(d.pop("id") for d in got["visits"][0]["dishes"])
    none = {"recipe_id": None, "recipe": None}
    assert got["visits"] == [{"id": visit_id, **visit, "dishes": [
        {**visit["dishes"][0], **none}, {**none, "name": "Tarte", "rating": None, "price": None, "photo_id": None}]}]
    listed = next(p for p in await ok(browser.get(f"{url}/places")) if p["id"] == place)
    assert (listed["visits"], listed["last_visit"]) == (1, "2026-05-01")
    await ok(browser.put(f"{url}/visits/{visit_id}", json={"visited_on": "2026-05-02"}))
    assert (await ok(browser.get(f"{url}/places/{place}")))["visits"][0]["dishes"] == []
    await ok(browser.delete(f"{url}/visits/{visit_id}"))
    for bad in ({"name": "x", "lat": 1}, {"name": "x", "lon": 1}, {"name": "x", "rating": 9},
                {"name": "x", "website": "javascript:alert(1)"}):
        assert (await browser.post(f"{url}/places", json=bad)).status_code == 422, bad
    found = await ok(browser.get(f"{url}/places/discover", params={"lat": 45.76, "lon": 4.835}))
    assert found[0]["place_id"] == place  # already ours


async def test_shared_place_hides_visits(app, provider, eater):
    browser, url, home = eater
    friend = await sign_in(app, provider, "neighbour")
    theirs = await new_household(friend, "Voisins")
    await link(browser, home, friend, theirs)
    place = (await ok(browser.post(f"{url}/places", json={"name": "Partagé", "rating": 4, "notes": "Miam"})))["id"]
    photo = (await ok(browser.post(f"{url}/photos", content=picture())))["id"]
    visit = (await ok(browser.post(f"{url}/places/{place}/visits", json={
        "visited_on": "2026-05-01", "people": ["Ana"], "dishes": [{"name": "x", "photo_id": photo}]})))["id"]
    seen = f"/api/h/{theirs}"
    assert (await friend.get(f"{seen}/places/{place}")).status_code == 404
    await ok(browser.put(f"{url}/places/{place}/shares/{theirs}"))
    got = await ok(friend.get(f"{seen}/places/{place}"))
    assert (got["rating"], got["notes"], got["visits"], got["shared_by"]) == (4, "Miam", [], "Gourmands")
    listed = (await ok(friend.get(f"{seen}/places")))[0]
    assert (listed["visits"], listed["last_visit"]) == (0, None)
    assert (await friend.get(f"{seen}/photos/{photo}")).status_code == 404
    assert (await friend.delete(f"{seen}/visits/{visit}")).status_code == 404
    assert (await friend.post(f"{seen}/places/{place}/visits", json={"visited_on": "2026-05-01"})).status_code == 404
    # Someone else's photo cannot be attached to our own dish either.
    copy = (await ok(friend.post(f"{seen}/places/{place}/copy")))["id"]
    stolen = {"visited_on": "2026-05-01", "dishes": [{"name": "x", "photo_id": photo}]}
    assert (await friend.post(f"{seen}/places/{copy}/visits", json=stolen)).status_code == 404
    mine = await ok(friend.get(f"{seen}/places/{copy}"))
    assert (mine["rating"], mine["notes"], mine["status"]) == (None, "", "to_try")


async def test_photos(app, provider, eater, owner):
    browser, url, home = eater
    exif = Image.Exif()
    exif[0x0112] = 6  # turned a quarter
    exif.get_ifd(0x8825)[2] = (45.0, 45.0, 0.0)  # where it was taken
    sent = picture((3000, 2000), exif=exif)
    assert Image.open(io.BytesIO(sent)).getexif().get_ifd(0x8825)
    photo = (await ok(browser.post(f"{url}/photos", content=sent)))["id"]
    got = await browser.get(f"{url}/photos/{photo}")
    image = Image.open(io.BytesIO(got.content))
    assert (got.headers["content-type"], image.size, dict(image.getexif())) == ("image/jpeg", (1067, 1600), {})
    await ok(browser.post(f"{url}/photos", content=picture(form="PNG")))
    for bad in (b"", b"<svg xmlns='http://www.w3.org/2000/svg'/>", picture()[:200], picture(form="GIF")):
        assert (await browser.post(f"{url}/photos", content=bad)).status_code == 422
    # Forgotten uploads disappear, files included; used ones stay.
    recipe = await new_recipe(browser, home, "Avec photo", photo_id=photo)
    unused = (await ok(browser.post(f"{url}/photos", content=picture())))["id"]
    await owner.execute("UPDATE photo SET created_at = now() - interval '2 days'")
    await ok(browser.post(f"{url}/photos", content=picture()))
    assert (await browser.get(f"{url}/photos/{unused}")).status_code == 404
    assert not photos.path(home, unused).exists() and photos.path(home, photo).exists()

    # A shared recipe shows its photo; a copy has its own.
    friend = await sign_in(app, provider, "viewer")
    theirs = await new_household(friend, "Curieux")
    await link(browser, home, friend, theirs)
    assert (await friend.get(f"/api/h/{theirs}/photos/{photo}")).status_code == 404
    await ok(browser.put(f"{url}/recipes/{recipe}/shares/{theirs}"))
    assert (await friend.get(f"/api/h/{theirs}/photos/{photo}")).status_code == 200
    copy = (await ok(friend.post(f"/api/h/{theirs}/recipes/{recipe}/copy")))["id"]
    own = (await ok(friend.get(f"/api/h/{theirs}/recipes/{copy}")))["photo_id"]
    assert own != photo and photos.path(theirs, own).exists()
    await ok(friend.delete(f"/api/h/{theirs}"))
    assert not photos.path(theirs, own).parent.exists()


async def test_body_too_large_is_refused_unread(eater):
    browser, url, _ = eater
    answer = await browser.post(f"{url}/photos", content=b"x", headers={"Content-Length": "99999999"})
    assert answer.status_code == 413
    assert (await browser.post(f"{url}/places", content=b"x", headers={"Content-Length": "1000001"})).status_code == 413
    assert (await browser.post(f"{url}/places", content=b"x", headers={"Content-Length": "x"})).status_code == 413


async def test_signed_out_bodies_are_small(app, eater):
    """Reading 33 MB of crafted JSON once took 1.5 GB, from anyone who could reach the vote page."""
    for path in ("/api/vote/open", "/api/vote/cast", "/api/auth/login", f"{eater[1]}/photos"):
        answer = await client(app).post(path, content=b"[" * 20_001, headers={"content-type": "application/json"})
        assert (answer.status_code, answer.json()["detail"]) == (401, "signed_out"), path


# ------------------------------------------------------------------- hours


def test_hours():
    lyon = (45.76, 4.83)
    noon = datetime(2026, 12, 30, 11, 30, tzinfo=UTC)  # 12:30 in Lyon, a Wednesday
    text = "Mo-Fr 12:00-14:00,19:00-22:30; Sa 19:00-02:00; PH off"
    assert hours.is_open(text, *lyon, noon) is True
    assert hours.is_open(text, *lyon, noon.replace(hour=14)) is False
    assert hours.is_open("", *lyon, noon) is hours.is_open("midi et soir", *lyon, noon) is None
    assert hours.is_open(text, None, None, noon) is None
    week = hours.week(text, *lyon, noon)
    assert week[0] == {"date": "2026-12-30", "spans": [["12:00", "14:00"], ["19:00", "22:30"]], "exceptional": False}
    assert week[2] == {"date": "2027-01-01", "spans": [], "exceptional": False}  # a public holiday
    assert week[3]["spans"] == [["19:00", "02:00"]] and week[4]["spans"] == []
    started = time.monotonic()
    for always in ("24/7", "Mo-Su 00:00-24:00"):
        assert {tuple(d["spans"][0]) for d in hours.week(always, *lyon, noon)} == {("00:00", "24:00")}
    assert time.monotonic() - started < 0.5  # it took 4 seconds, and the whole server waited


# ------------------------------------------------------------------- links


@pytest.mark.parametrize("url, expected", [
    ("https://www.google.com/maps/place/Le+Petit+Zinc/@45.7,4.8,17z/data=!3m1!4b1!4m6!3m5!1s0x0:0x1!8m2!3d45.76!4d4.835",
     {"name": "Le Petit Zinc", "lat": 45.76, "lon": 4.835}),
    ("https://www.google.fr/maps/place/Caf%C3%A9+d'%C3%89t%C3%A9/@45.5,4.5,17z", {"name": "Café d'Été", "lat": 45.5, "lon": 4.5}),
    ("https://www.google.com/maps?q=45.76,4.835", {"lat": 45.76, "lon": 4.835}),
    ("https://consent.google.com/m?continue=https://www.google.com/maps/place/Zinc/@45.5,4.5,17z&gl=FR",
     {"name": "Zinc", "lat": 45.5, "lon": 4.5}),
    ("https://maps.apple.com/?ll=45.76,4.835&q=Le%20Petit%20Zinc", {"name": "Le Petit Zinc", "lat": 45.76, "lon": 4.835}),
    ("https://www.openstreetmap.org/node/1", {"osm_id": "node/1"}),
    ("https://maps.app.goo.gl/abc", {}), ("https://google.com.evil.example/maps/place/X/@1.0,1.0", {}),
    ("https://example.com/", {}),
])
def test_map_links(url, expected):
    assert place_links.parse(url) == expected


async def test_link_route(eater, monkeypatch):
    browser, url, _ = eater

    async def follow(address, enough):
        final = "https://www.google.com/maps/place/Restaurant+Le+Petit+Zinc/@45.7601,4.8351,17z"
        assert enough(final) and not enough(address)
        return final

    async def page(address):
        return "<title>Accueil</title><meta property='og:site_name' content='Chez Moi &amp; Toi'>", address

    monkeypatch.setattr(api.places, "follow", follow)
    monkeypatch.setattr(api.places, "fetch_page", page)

    async def read(address):
        return await ok(browser.post(f"{url}/places/link", json={"url": address}))

    short = await read("https://maps.app.goo.gl/abc")
    assert (short["osm_id"], short["name"]) == ("node/1", "Le Petit Zinc")
    assert (await read("https://www.petitzinc.example/menu"))["osm_id"] == "node/1"
    unknown = await read("https://chezmoi.example/")
    assert (unknown["name"], unknown["lat"], unknown["source_url"]) == ("Chez Moi & Toi", None, "https://chezmoi.example/")
    assert "osm_id" not in await read("https://chaine.example/")  # two places: we do not know which
    assert (await browser.post(f"{url}/places/link", json={"url": "https://www.openstreetmap.org/node/99"})).status_code == 422


# ----------------------------------------------------------------- imports

GOOGLE_JSON = json.dumps({"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [4.835, 45.76]}, "properties": {
        "date": "2024-01-01T00:00:00Z", "google_maps_url": "http://maps.google.com/?cid=1",
        "location": {"name": "Restaurant Le Petit Zinc", "address": "1 rue X, 69001 Lyon, France", "country_code": "FR"}}},
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]}, "properties": {
        "Title": "Ancien format", "Location": {"Address": "2 rue Y"}, "Google Maps URL": "http://maps.google.com/?cid=2"}},
]})
FRENCH_CSV = ("\ufeffTitre,Note,URL,Tags,Commentaire\n,,,,\n"
              "Bar Odéon,Terrasse,https://www.google.com/maps/place/Bar+Od%C3%A9on/data=!4m2!3m1!1s0x1:0x2,,\n"
              "Chez Paulette,,https://www.google.com/maps/place/x/data=!4m2!3m1!1s0x1:0x3,,Réserver\n"
              "Musée des Tests,,https://www.google.com/maps/place/x/data=!4m2!3m1!1s0x1:0x4,,\n")
MAPSTR_CSV = ("date,name,address,icon,userComment,rating,tags,photos\n"
              '2024-01-01,Le Petit Zinc,"1 rue X, Lyon",restaurant,,4.5,bouchon#To try,\n'
              "2024-01-02,Glacier Neuf,,cafe,Bon,,glace,\n")
MAPSTR_JSON = json.dumps({"type": "FeatureCollection", "features": [
    {"type": "Feature", "geometry": {"type": "Point", "coordinates": [4.835, 45.76]}, "properties": {
        "name": "Le Petit Zinc", "address": "1 rue X, Lyon", "icon": "restaurant", "userComment": "Top",
        "tags": [{"name": "bouchon", "color": "#f00"}, {"name": "To try", "color": "#0f0"}]}}]})


def test_read_takeout():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("Takeout/Maps (vos adresses)/Adresses enregistrées.json", GOOGLE_JSON)
        z.writestr("Takeout/Enregistré/Envie d'y aller.csv", FRENCH_CSV)
        z.writestr("Takeout/archive_browser.html", "<html>")
    places = {p["name"]: p for p in place_import.read([("takeout.zip", out.getvalue())])}
    assert set(places) == {"Restaurant Le Petit Zinc", "Ancien format", "Bar Odéon", "Chez Paulette", "Musée des Tests"}
    assert places["Restaurant Le Petit Zinc"]["lat"] == 45.76
    assert places["Ancien format"]["lat"] is None and places["Ancien format"]["address"] == "2 rue Y"
    assert (places["Bar Odéon"]["status"], places["Bar Odéon"]["notes"], places["Bar Odéon"]["tags"]) == ("to_try", "Terrasse", [])
    assert places["Chez Paulette"]["notes"] == "Réserver"


def test_read_google_list_in_english():
    text = "My summer list\nTitle,Note,URL,Comment\nZinc,a,https://maps.google.com/?cid=1,b\n"
    [place] = place_import.read([("Summer.csv", text.encode())])
    assert (place["name"], place["notes"], place["tags"], place["status"]) == ("Zinc", "a\nb", ["summer"], None)


def test_read_mapstr_pair():
    places = {p["name"]: p for p in place_import.read(
        [("mapstr.csv", MAPSTR_CSV.encode()), ("mapstr.geojson", MAPSTR_JSON.encode())])}
    zinc = places["Le Petit Zinc"]
    assert (zinc["rating"], zinc["lat"], zinc["notes"], zinc["tags"], zinc["status"]) == (4.5, 45.76, "Top", ["bouchon"], "to_try")
    assert places["Glacier Neuf"]["status"] == "visited"


def test_hostile_files():
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("a.json", b"0" * (place_import.MAX_BYTES + 1))
    for data in (bomb.getvalue(), b"PK\x03\x04garbage"):
        with pytest.raises(place_import.Unreadable):
            place_import.read([("x.zip", data)])
    for name, data in [("a.json", b"[" * 100_000), ("a.json", b"[1]"), ("a.csv", b"\x00\xff"), ("a.csv", b""),
                       ("a.json", b'{"features": [1, {"properties": {"location": 3, "name": 4}}]}')]:
        assert place_import.read([(name, data)]) == []


async def test_import_twice_adds_once(app, provider):
    browser = await sign_in(app, provider, "importer")
    url = f"/api/h/{await new_household(browser, 'Import')}/places"
    files = [("files", ("Envie d'y aller.csv", FRENCH_CSV.encode())), ("files", ("s.json", GOOGLE_JSON.encode()))]

    async def read(**near):
        return {p["name"]: p for p in await ok(browser.post(f"{url}/import/read", files=files, params=near))}

    found = await read()
    assert found["Restaurant Le Petit Zinc"]["osm_id"] == "node/1" and "guessed" not in found["Restaurant Le Petit Zinc"]
    assert (found["Bar Odéon"]["osm_id"], found["Bar Odéon"]["guessed"]) == ("node/4", True)  # the only one in France
    assert "osm_id" not in found["Chez Paulette"]  # two of them
    assert "osm_id" not in found["Musée des Tests"]
    found = await read(lat=45.75, lon=4.85)
    assert found["Chez Paulette"]["osm_id"] == "node/2"

    fields = set(api.places.COLUMNS)
    body = {"places": [{k: v for k, v in {**p, "status": p["status"] or "visited"}.items() if k in fields}
                       for p in found.values()]}
    assert await ok(browser.post(f"{url}/import", json=body)) == {"added": 5, "skipped": 0}
    assert await ok(browser.post(f"{url}/import", json=body)) == {"added": 0, "skipped": 5}
    assert all(p["exists"] for p in (await read(lat=45.75, lon=4.85)).values())
    assert len(await ok(browser.get(url))) == 5


def test_same_name():
    assert names.same_name("Restaurant Le Petit Zinc", "le petit zinc")
    assert names.same_name("Café de la Gare", "Gare")
    assert not names.same_name("Chez Paul", "Chez Marie")
    assert not names.same_name("Le Bistrot", "Le Café")


async def test_opinions(eater, app, provider):
    """A score and a note, without a visit."""
    browser, url, _ = eater
    place = (await ok(browser.post(f"{url}/places", json={"name": "Zinc"})))["id"]
    here = f"{url}/places/{place}"

    async def got():
        return await ok(browser.get(here))

    await ok(browser.patch(f"{here}/opinion", json={"notes": "Conseillé par Ana"}))
    p = await got()
    assert (p["status"], p["rating"], p["notes"], p["dishes"]) == ("to_try", None, "Conseillé par Ana", [])
    await ok(browser.patch(f"{here}/opinion", json={"rating": 4}))
    p = await got()
    assert (p["status"], p["rating"], p["notes"]) == ("visited", 4, "Conseillé par Ana")
    await ok(browser.patch(f"{here}/opinion", json={"rating": None}))
    assert ((await got())["rating"], (await got())["status"]) == (None, "visited")
    assert (await browser.patch(f"{here}/opinion", json={"rating": 9})).status_code == 422

    dish = (await ok(browser.post(f"{here}/dishes", json={"name": "Quenelle", "rating": 5, "notes": "Sauce Nantua"})))["id"]
    recipe = await new_recipe(browser, url.split("/")[-1], "Quenelle maison")
    await ok(browser.put(f"{here}/dishes/{dish}/recipe", json={"recipe_id": recipe}))
    await ok(browser.put(f"{here}/dishes/{dish}", json={"name": "Quenelles", "rating": 3.5}))  # keeps its recipe
    assert (await got())["dishes"] == [{"id": dish, "name": "Quenelles", "rating": 3.5, "notes": "", "recipe_id": recipe, "recipe": "Quenelle maison"}]
    seen = (await ok(browser.get(f"{url}/recipes/{recipe}")))["dishes"]
    assert [(d["name"], d["place"], d["visited_on"]) for d in seen] == [("Quenelles", "Zinc", None)]
    await ok(browser.delete(f"{here}/dishes/{dish}"))
    assert (await got())["dishes"] == []


async def test_look_at_a_known_place(eater):
    browser, url, _ = eater
    seen = await ok(browser.get(f"{url}/places/known/way/3"))
    assert (seen["name"], seen["open"], seen["week"], seen["vegan"], seen["place_id"]) == ("Chez Paulette", None, None, True, None)
    place = (await ok(browser.post(f"{url}/places", json={"name": "Chez Paulette", "osm_id": "way/3", "lat": 45.83, "lon": 1.26})))["id"]
    assert (await ok(browser.get(f"{url}/places/known/way/3")))["place_id"] == place
    assert (await browser.get(f"{url}/places/known/node/404")).status_code == 404


async def test_search_without_addresses(eater, monkeypatch):
    browser, url, _ = eater

    async def never(*_):
        raise AssertionError("nothing typed here goes to the address service")

    monkeypatch.setattr(api.places.geocode, "search", never)
    found = await ok(browser.get(f"{url}/places/search", params={"q": "paulette", "lat": 45.83, "lon": 1.26, "addresses": False}))
    assert [p["city"] for p in found["places"]] == ["Limoges", "Lyon"] and found["addresses"] == []


async def test_search_with_filters(eater):
    browser, url, _ = eater

    async def look(**params):
        got = await ok(browser.get(f"{url}/places/search", params={"q": "paulette", "lat": 45.83, "lon": 1.26, "addresses": False, **params}))
        return [p["city"] for p in got["places"]], got["hidden"]

    assert await look() == (["Limoges", "Lyon"], False)
    assert await look(radius=5000) == (["Limoges"], True)
    assert await look(cuisine=["french", "japanese"]) == (["Lyon"], True)
    assert await look(diet="vegetarian") == (["Limoges"], True)
    assert await look(open_now=True) == ([], True)  # one closed, one unknown
    assert await look(kind="bar") == ([], True)
    both = await ok(browser.get(f"{url}/places/discover", params={"lat": 45.76, "lon": 4.835, "radius": 3000, "cuisine": ["burger", "regional"]}))
    assert [p["name"] for p in both] == ["Le Petit Zinc", "Burger Un"]
