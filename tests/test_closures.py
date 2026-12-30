"""Nutrition, seasons, closures and "cook that dish"."""

from dataclasses import replace
from datetime import date
from uuid import UUID, uuid4

import pytest

import api.places
import closures
import db
import ingredients
import nutrition
import osm
import seasons
from config import settings
from helpers import link, new_household, new_recipe, ok, sign_in
from test_deciding import ask, codes
from test_places import KNOWN
from test_week import home  # noqa: F401 (home is a fixture)

FOODS = ingredients.foods()


def read(*raws):
    lines = [ingredients.read(raw, {}) for raw in raws]
    return [{k: getattr(x, k) for k in ("raw", "status", "food", "unit", "quantity", "quantity_max")} for x in lines]


def test_the_tables_name_foods_we_know():
    table = nutrition._table()
    cooked = {f for f in table if f not in FOODS}
    assert set(FOODS) <= set(table) and all(f.rsplit("-", 1)[0] in FOODS and f.rsplit("-", 1)[1] in ("cuit", "sec") for f in cooked)
    # Not a gram more of nutrients than of food, and energy that agrees with them.
    for food, v in table.items():
        if v["kcal"] is None:
            continue
        assert v["protein"] + v["carbs"] + v["fat"] <= 101 and 0 <= v["kcal"] <= 900, food
        if FOODS.get(food) is None or FOODS[food].aisle not in ("alcohol", "spices", "condiments"):
            assert abs(4 * v["protein"] + 4 * v["carbs"] + 9 * v["fat"] + 2 * (v["fibre"] or 0) - v["kcal"]) <= 45, food
    assert set(seasons.months()) <= set(FOODS) and all(m <= set(range(1, 13)) and len(m) < 12 for m in seasons.months().values())
    named = {f for by_food in nutrition._PORTIONS.values() for f in by_food} | set(nutrition._DENSITY) | nutrition._TRIFLE | set(nutrition._WHOLE)
    assert named <= set(FOODS), named - set(FOODS)
    assert set(nutrition._PORTIONS) | set(nutrition._ANY) | set(nutrition._G) | set(nutrition._ML) <= ingredients.UNITS | {"cm"}


@pytest.mark.parametrize(("raw", "grams"), [
    ("250 g de farine", 250), ("1 kg de pommes de terre", 1000), ("2 oignons", 200), ("3 gousses d'ail", 15),
    ("20 cl de lait", 200), ("2 cuillères à soupe d'huile d'olive", 27.6), ("1 poulet", 900), ("1 Poulet (escalope)", 150),
    ("3 à 4 carottes", 350), ("1 boîte de tomates pelées", 400), ("du beurre", None), ("1 paquet de riz", None), ("un truc bizarre", None),
])
def test_weights(raw, grams):
    assert nutrition.grams(read(raw)[0]) == (grams if grams is None else pytest.approx(grams))


def test_estimate():
    got = nutrition.estimate(read("200 g de farine", "100 g de beurre", "sel", "1 pincée de poivre"), 4)
    assert got == {"servings": 4, "missing": [], "kcal": 364, "protein": 5, "carbs": 37, "fat": 21, "fibre": 2}
    # Dry and cooked are not the same food.
    dry, tin = (nutrition.estimate(read(x), None)["kcal"] for x in ("265 g de pois chiches secs", "1 boîte de pois chiches"))
    assert dry > 2.5 * tin
    # What is left out is named; past a third, no figure.
    got = nutrition.estimate(read("200 g de farine", "100 g de sucre", "un truc bizarre"), 4)
    assert got["missing"] == ["un truc bizarre"] and got["kcal"]
    assert nutrition.estimate(read("200 g de farine", "un truc bizarre"), 4)["kcal"] is None
    assert nutrition.estimate(read("200 g de farine", "2 oeufs", "1 l d'huile"), 4)["missing"] == ["1 l d'huile"]
    assert nutrition.estimate(read("sel"), 4) is None


def test_seasons():
    lines = {"tomate": ["3 tomates"], "poireau": ["2 poireaux"], "petit-pois": ["200 g de petits pois surgelés"], "sel": ["sel"]}
    assert seasons.judge(lines, 1) == ({"poireau"}, {"tomate"})
    assert seasons.judge(lines, 7) == ({"tomate"}, {"poireau"})


async def test_cook_that_dish(app, provider, home):  # noqa: F811
    recipe = await new_recipe(home.web, home.id, "Quenelles", servings=2, ingredients=["200 g de farine", "2 poireaux"])
    place = (await ok(home.web.post(f"{home.url}/places", json={"name": "Zinc"})))["id"]
    visit = (await ok(home.web.post(f"{home.url}/places/{place}/visits", json={
        "visited_on": "2026-05-01", "dishes": [{"name": "Quenelle", "rating": 5}]})))["id"]

    async def dish():
        return (await ok(home.web.get(f"{home.url}/places/{place}")))["visits"][0]["dishes"][0]

    url = f"{home.url}/visits/{visit}/dishes/{(await dish())['id']}/recipe"
    await ok(home.web.put(url, json={"recipe_id": recipe}))
    assert ((await dish())["recipe_id"], (await dish())["recipe"]) == (recipe, "Quenelles")
    got = await ok(home.web.get(f"{home.url}/recipes/{recipe}"))
    assert got["dishes"] == [{"name": "Quenelle", "photo_id": None, "rating": 5, "visited_on": "2026-05-01", "place_id": place, "place": "Zinc"}]
    assert got["seasonal"] == ["poireau"] and got["nutrition"]["kcal"] > 300
    assert codes((await ask(home, where="home"))[0]["Quenelles"])["dish_out"]["place"] == "Zinc"

    # A recipe that is only shared with us cannot be linked, and those we share it with see no visit.
    other = await sign_in(app, provider, "cook")
    theirs = await new_household(other, "Ailleurs")
    await link(other, theirs, home.web, home.id)
    foreign = await new_recipe(other, theirs, "Curry")
    await ok(other.put(f"/api/h/{theirs}/recipes/{foreign}/shares/{home.id}"))
    assert (await home.web.put(url, json={"recipe_id": foreign})).status_code == 404
    bad = {"visited_on": "2026-05-01", "dishes": [{"name": "x", "recipe_id": foreign}]}
    assert (await home.web.post(f"{home.url}/places/{place}/visits", json=bad)).status_code < 500
    await ok(home.web.put(f"{home.url}/recipes/{recipe}/shares/{theirs}"))
    assert (await ok(other.get(f"/api/h/{theirs}/recipes/{recipe}")))["dishes"] == []
    # Deleting the recipe leaves the memory of the dish.
    await ok(home.web.delete(f"{home.url}/recipes/{recipe}"))
    assert (await dish())["name"] and (await dish())["recipe_id"] is None


def establishment(siret, state="A", closed=None, sign="Le Petit Zinc"):
    return {"nom_complet": "HOLDING", "matching_etablissements": [{
        "siret": siret, "etat_administratif": state, "date_fermeture": closed, "liste_enseignes": [sign] if sign else None,
        "nom_commercial": None, "adresse": "1 rue de l'Exemple"}]}


@pytest.fixture
async def clean(owner):
    """The other tests expect none of this public data."""
    yield
    for table in ("business", "osm_place", "reference_state"):
        await owner.execute(f"DELETE FROM {table}")


async def test_closures(home, clean, monkeypatch, tmp_path):  # noqa: F811
    (tmp_path / "places.csv").write_text(KNOWN, encoding="utf-8-sig")
    await osm.load(tmp_path / "places.csv")
    on = replace(settings, business_url="https://register.example")
    monkeypatch.setattr(closures, "settings", on)
    monkeypatch.setattr(api.places, "settings", on)
    monkeypatch.setattr(closures, "PAUSE", 0)
    asked, register = [], {}

    async def answer(client, path, **params):
        asked.append(params)
        return register.get(params.get("q"), []) if path == "search" else register["around"]

    monkeypatch.setattr(closures, "_ask", answer)
    zinc = (await ok(home.web.post(f"{home.url}/places", json={"name": "Petit Zinc", "osm_id": "node/1", "lat": 45.76, "lon": 4.835})))["id"]
    lost = (await ok(home.web.post(f"{home.url}/places", json={"name": "Disparu", "osm_id": "node/99", "lat": 45.9, "lon": 4.9})))["id"]
    other = (await ok(home.web.post(f"{home.url}/places", json={"name": "Autre nom", "osm_id": "node/2", "lat": 45.761, "lon": 4.836})))["id"]

    async def alerts():
        return {p["id"]: p["alert"] and p["alert"]["kind"] for p in await ok(home.web.get(f"{home.url}/places"))}

    register["12345678900011"] = [establishment("12345678900011", "F", "2026-03-01")]
    await closures.check_all()
    assert "12345678900011" in [p["q"] for p in asked]
    # Looked at a moment ago: not asked again.
    asked.clear()
    await closures.check_all()
    assert "12345678900011" not in [p["q"] for p in asked]
    assert await alerts() == {zinc: "closed", lost: "gone", other: "renamed"}
    found, raw = await ask(home, where="out")
    assert raw["removed"]["gone"] == 2 and "Petit Zinc" not in found

    # "Still open": that alert goes, and the place is proposed again.
    alert = (await ok(home.web.get(f"{home.url}/places/{zinc}")))["alert"]
    assert alert["date"] == "2026-03-01"
    await ok(home.web.put(f"{home.url}/places/{zinc}/alert", json={"key": alert["key"]}))
    assert (await alerts())[zinc] is None

    # A place without a number: the person says which establishment it is.
    got = await ok(home.web.get(f"{home.url}/places/{lost}"))
    assert got["can_check"] is True
    register["around"] = [establishment("1" * 14, sign="Cantine"), establishment("2" * 14, sign="Disparu"),
                          establishment("3" * 14, "F", "2010-01-01")]
    near = await ok(home.web.get(f"{home.url}/places/{lost}/business"))
    assert [(b["name"], b["same"]) for b in near] == [("Disparu", True), ("Cantine", False)]
    register["2" * 14] = [establishment("2" * 14)]
    await ok(home.web.put(f"{home.url}/places/{lost}/business", json={"siret": "2" * 14}))
    got = await ok(home.web.get(f"{home.url}/places/{lost}"))
    assert got["alert"] is None and got["can_check"] is False  # open says the register, whatever the map
    # The wrong one, closed: the choice can be made again.
    mine = (await ok(home.web.post(f"{home.url}/places", json={"name": "Seul", "lat": 45.5, "lon": 4.5})))["id"]
    register["5" * 14] = [establishment("5" * 14, "F", "2026-02-01")]
    await ok(home.web.put(f"{home.url}/places/{mine}/business", json={"siret": "5" * 14}))
    got = await ok(home.web.get(f"{home.url}/places/{mine}"))
    assert got["alert"]["kind"] == "closed" and got["can_check"] is True
    # An unknown number is unknown, not closed.
    await ok(home.web.put(f"{home.url}/places/{lost}/business", json={"siret": "4" * 14}))
    assert (await alerts())[lost] == "gone"


async def test_the_check_learns_no_household(home):  # noqa: F811
    """The background job gets numbers. A signed-in person cannot call its function for them."""
    await ok(home.web.post(f"{home.url}/places", json={"name": "Suivi", "siret": "98765432100011"}))
    async with db.system_tx() as conn:
        assert "98765432100011" in [r[0] for r in await conn.fetch("SELECT sirets_to_check()")]
        assert await conn.fetch("SELECT * FROM place") == []
    async with db.tx(uuid4()) as conn:
        assert await conn.fetch("SELECT sirets_to_check()") == []


async def test_waiting(home, owner):  # noqa: F811
    place = (await ok(home.web.post(f"{home.url}/places", json={"name": "Un jour"})))["id"]
    assert (await ok(home.web.get(f"{home.url}/places/{place}")))["waiting"] is None
    await owner.execute("UPDATE place SET created_at = now() - interval '200 days' WHERE id = $1::uuid", UUID(place))
    assert (await ok(home.web.get(f"{home.url}/places/{place}")))["waiting"] < str(date.today())
    assert "waiting" in codes((await ask(home, where="out"))[0]["Un jour"])
