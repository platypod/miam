import httpcore
import httpx
import pytest

import api.recipes
import fetch
import importer
from conftest import PROVIDER_PORT
from helpers import link, new_household, new_recipe, ok, sign_in

PAGE = """<html><head><script type="application/ld+json">
{"@context": "https://schema.org", "@type": "Recipe", "name": "Tarte &amp; pommes : la meilleure recette",
 "recipeYield": "6 personnes", "prepTime": "PT20M", "cookTime": "PT1H",
 "recipeIngredient": ["3 pommes", "200 g de farine", "Sel, poivre"],
 "recipeInstructions": [{"@type": "HowToStep", "text": "Couper <b>les pommes</b>."},
                        {"@type": "HowToStep", "text": "Cuire 1 h."}]}
</script></head><body></body></html>"""


@pytest.fixture(scope="module")
async def cook(app, provider):
    browser = await sign_in(app, provider, "cook")
    home = await new_household(browser, "Cuisine")
    return browser, f"/api/h/{home}/recipes", home


async def test_write_read_update(cook):
    browser, url, home = cook
    recipe = await new_recipe(
        browser, home, "Gratin", servings=4, prep_minutes=15, cook_minutes=60, tags=["Hiver", "hiver", "four"],
        steps=["Éplucher.", "Cuire 1 h."], ingredients=["Pour le plat :", "1 kg de pommes de terre", "Sel, poivre"],
    )
    got = await ok(browser.get(f"{url}/{recipe}"))
    assert (got["servings"], got["tags"], len(got["steps"])) == (4, ["hiver", "four"], 2)
    assert [(i["raw"], i["status"], i["food"]) for i in got["ingredients"]] == [
        ("Pour le plat :", "heading", None), ("1 kg de pommes de terre", "read", "pomme-de-terre"),
        ("Sel", "read", "sel"), ("Poivre", "read", "poivre")]
    listed = next(r for r in await ok(browser.get(url)) if r["id"] == recipe)
    assert set(listed["foods"]) == {"pomme-de-terre", "sel", "poivre"}


async def test_corrections_are_kept_and_remembered(cook):
    browser, url, home = cook
    recipe = await new_recipe(browser, home, "Soupe", ingredients=["2 patidoux", "1 oignon"])
    line = (await ok(browser.get(f"{url}/{recipe}")))["ingredients"][0]
    assert line["status"] == "unread"
    await ok(browser.patch(f"{url}/{recipe}/ingredients/{line['id']}", json={"quantity": 2, "food": "potiron"}))

    # Editing the rest of the recipe keeps the correction, and scaling still works.
    await ok(browser.put(f"{url}/{recipe}", json={"title": "Soupe", "ingredients": ["1 ail", "2 patidoux"]}))
    line = (await ok(browser.get(f"{url}/{recipe}")))["ingredients"][1]
    assert (line["status"], line["food"], line["qty_start"]) == ("checked", "potiron", 0)

    # The next recipe already knows, for this household only.
    other = await new_recipe(browser, home, "Purée", ingredients=["500 g de patidoux"])
    line = (await ok(browser.get(f"{url}/{other}")))["ingredients"][0]
    assert (line["status"], line["food"]) == ("read", "potiron")
    elsewhere = await new_household(browser, "Ailleurs")
    other = await new_recipe(browser, elsewhere, "Purée", ingredients=["500 g de patidoux"])
    line = (await ok(browser.get(f"/api/h/{elsewhere}/recipes/{other}")))["ingredients"][0]
    assert line["status"] == "unread"


async def test_correction_refuses_unknown_values(cook):
    browser, url, home = cook
    recipe = await new_recipe(browser, home, "Test", ingredients=["1 oignon"])
    line = (await ok(browser.get(f"{url}/{recipe}")))["ingredients"][0]["id"]
    for body in ({"food": "licorne"}, {"unit": "parsec"}, {"quantity": 0}):
        assert (await browser.patch(f"{url}/{recipe}/ingredients/{line}", json=body)).status_code == 422


async def test_shared_and_copied_with_ingredients(app, provider, cook):
    browser, url, home = cook
    friend = await sign_in(app, provider, "guest")
    theirs = await new_household(friend, "Invités")
    await link(browser, home, friend, theirs)
    recipe = await new_recipe(browser, home, "Partagée", ingredients=["3 oeufs"], steps=["Battre."])
    seen = f"/api/h/{theirs}/recipes"
    assert (await friend.get(f"{seen}/{recipe}")).status_code == 404
    await ok(browser.put(f"{url}/{recipe}/shares/{theirs}"))
    got = await ok(friend.get(f"{seen}/{recipe}"))
    assert got["ingredients"][0]["food"] == "oeuf"
    line = got["ingredients"][0]["id"]
    assert (await friend.patch(f"{seen}/{recipe}/ingredients/{line}", json={"food": "ail"})).status_code == 404
    copy = (await ok(friend.post(f"{seen}/{recipe}/copy")))["id"]
    await ok(browser.delete(f"{url}/{recipe}"))
    got = await ok(friend.get(f"{seen}/{copy}"))
    assert (got["ingredients"][0]["food"], got["steps"]) == ("oeuf", ["Battre."])


# ------------------------------------------------------------------ import


def test_draft():
    draft = importer.draft(PAGE, "https://example.com/tarte")
    assert draft == {
        "title": "Tarte & pommes", "servings": 6, "prep_minutes": 20, "cook_minutes": 60,
        "ingredients": ["3 pommes", "200 g de farine", "Sel", "Poivre"],
        "steps": ["Couper les pommes.", "Cuire 1 h."], "source_url": "https://example.com/tarte", "image": ""}
    assert importer.draft("<html><body>Rien ici</body></html>", "https://example.com/") is None


async def test_import_route(cook, monkeypatch):
    browser, url, _ = cook

    async def page(address):
        return PAGE, address

    monkeypatch.setattr(api.recipes, "fetch_page", page)
    assert (await ok(browser.post(f"{url}/import", json={"url": "https://example.com/t"})))["servings"] == 6


@pytest.mark.parametrize("address", [
    "127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.169.254", "100.64.0.1", "0.0.0.0",
    "::1", "fe80::1", "fc00::1", "::ffff:10.0.0.5", "64:ff9b::a00:5", "2002:a00:5::", "224.0.0.1",
])
def test_private_addresses(address):
    assert not fetch.is_public(address)


def test_public_addresses():
    assert fetch.is_public("1.1.1.1") and fetch.is_public("2606:4700:4700::1111")


@pytest.fixture
def inside(provider, monkeypatch):
    """The fake provider really listens on 127.0.0.1. Let its port through, so that
    only the address check stands in the way."""
    monkeypatch.setattr(fetch, "PORTS", {80, 443, PROVIDER_PORT})
    return PROVIDER_PORT


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "2130706433", "0x7f.1", "[::ffff:127.0.0.1]"])
async def test_import_cannot_reach_inside(cook, inside, monkeypatch, host):
    browser, path, _ = cook
    url = f"http://{host}:{inside}/.well-known/openid-configuration"
    answer = await browser.post(f"{path}/import", json={"url": url})
    assert (answer.status_code, answer.json()["detail"]) == (422, "import_unreachable")
    if host == "127.0.0.1":  # without the check, the same request does get in
        monkeypatch.setattr(fetch, "is_public", lambda address: True)
        assert "issuer" in (await fetch.fetch_page(url))[0]


async def test_guard_checks_redirects_and_every_answer(monkeypatch):
    """A public name that redirects to, or also resolves to, a private address."""
    backend = fetch._PublicOnly()

    async def lookup(self, host, port, **kwargs):
        return [(2, 1, 6, "", ("93.184.216.34", port)), (2, 1, 6, "", ("10.0.0.5", port))]

    monkeypatch.setattr("asyncio.base_events.BaseEventLoop.getaddrinfo", lookup)
    with pytest.raises(httpcore.ConnectError, match="address not allowed"):
        await backend.connect_tcp("rebind.example", 443)
    with pytest.raises(httpcore.ConnectError, match="port not allowed"):
        await backend.connect_tcp("example.com", 5432)
    # Redirects open their connection through the same guarded pool.
    assert isinstance(fetch.PublicTransport()._pool._network_backend, fetch._PublicOnly)
    assert issubclass(fetch.PublicTransport, httpx.AsyncHTTPTransport)
