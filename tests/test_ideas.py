"""Public recipes, filters over people's tastes, and what a household usually buys."""

import json
import uuid

import pytest

import public_recipes
from api import discover
from fetch import FetchError
from helpers import new_recipe, ok
from public_recipes import Found
from test_deciding import ask, codes, tonight_at
from test_stock import day
from test_week import change, home, new  # noqa: F401 (home is a fixture)

WIKI = """{{Livre de cuisine}}
[[Image:Gratin.jpg|right|Un [[gratin]].]]
Temps de préparation : 20 min, temps de cuisson : 1 h 10.
== Ingrédients pour 4 personnes ==
* 1 kg de {{i|pomme de terre|pommes de terre}},
* 2 {{i'|œuf}}s,
* {{unité|50|g}} d'{{i|'=oui|emmental}}
=== Sauce ===
* 20 cl de [[Livre de cuisine/Crème|crème]]<ref>fraîche</ref>
== Préparation ==
# Préchauffez le four.
# ''Mélangez'' le tout.
[[Catégorie:Cuisine savoyarde]] [[Catégorie:Plat principal|Gratin]]
"""


def test_reading_a_wiki_page():
    r = public_recipes.read_wiki("Livre de cuisine/Gratin savoyard2", WIKI)
    assert r.title == "Gratin savoyard" and r.url.endswith("/wiki/Livre_de_cuisine/Gratin_savoyard2")
    assert r.lines == ["1 kg de pommes de terre", "2 œufs", "50 g d'emmental", "Sauce :", "20 cl de crème"]
    assert r.steps == ["Préchauffez le four.", "Mélangez le tout."]
    assert (r.servings, r.prep_minutes, r.cook_minutes, r.tags) == (4, 20, 70, ["plat", "savoyarde"])
    # Two lists of ingredients are two recipes: refused rather than mixed.
    assert public_recipes.read_wiki("Livre de cuisine/X", WIKI + "== Ingrédients (variante) ==\n* 1 œuf") is None
    assert public_recipes.read_wiki("Livre de cuisine/Recettes bretonnes", WIKI) is None


def test_reading_the_other_sources():
    metro = public_recipes.read_metro([{
        "recipe_id": "M1", "title": "Moules", "url": "https://www.metro.fr/m", "servings": 4, "duration": {"minutes": 40},
        "category": {"fr": "Plats du jour"}, "steps": [{"section": "LA CUISSON", "text": "Cuire"}],
        "ingredients": [{"section": "POUR LA SAUCE", "raw": "25g Beurre"}, {"section": "POUR LA SAUCE", "raw": "pm Sel"},
                        {"section": None, "raw": "3 kg – Moules"}]}])[0]
    assert metro.lines == ["Pour la sauce :", "25 g Beurre", "Sel", "3 kg Moules"] and metro.steps == ["La cuisson :", "Cuire"]
    step = json.dumps([{"type": "paragraph", "children": [{"text": "Cuire "}, {"text": "vite", "bold": True}]},
                       {"type": "bulleted-list", "children": [{"type": "list-item", "children": [{"text": "Servir"}]}]}])
    recipe = {"@context": "https://schema.org", "@type": "Recipe", "name": "Quiche", "recipeCategory": "FULL_COURSE", "prepTime": "PT15M",
              "recipeIngredient": ["3 Œufs", "2 Poireau"], "recipeInstructions": [{"@type": "HowToStep", "name": "Étape 1", "text": step}]}
    page = (f'<html><script type="application/ld+json">{json.dumps(recipe)}</script>'
            '<script>{"portions":4}</script></html>')
    r = public_recipes.read_mangerbouger("1-quiche", page)
    assert (r.title, r.servings, r.prep_minutes, r.tags, r.steps) == ("Quiche", 4, 15, ["plat"], [])
    draft = public_recipes.importer.draft(page, r.url)
    assert draft["steps"] == ["Cuire vite", "Servir"] and draft["servings"] == 4


@pytest.fixture
async def public(monkeypatch):
    """Three recipes from a source that only exists here."""
    shelf = [Found("1", "Poêlée de poireaux", "https://example.org/1", ["3 poireaux", "1 oignon"], ["Cuire."], 4, 10, 10, ["plat"]),
             Found("2", "Omelette italienne", "https://example.org/2", ["6 œufs", "50 g de parmesan"], [], 2, 5, 5, ["plat"]),
             Found("3", "Gâteau au chocolat", "https://example.org/3", ["200 g de chocolat noir", "100 g de sucre"], ["Cuire."], 6, 10, 30, ["dessert"])]

    async def source(known):
        for found in shelf:
            yield found.ref if known(found.ref) else found

    monkeypatch.setitem(public_recipes.SOURCES, "shelf", source)
    assert await public_recipes.refresh("shelf") == 3
    yield shelf
    async with public_recipes.db.system_tx() as conn:
        await conn.execute("DELETE FROM public_recipe")


async def test_refresh(public, owner):
    async def titles():
        return [r["title"] for r in await owner.fetch("SELECT title FROM public_recipe ORDER BY ref")]

    ids = await owner.fetch("SELECT id FROM public_recipe ORDER BY ref")
    # Read not long ago: not read again. Gone from the source: gone here.
    public[0].title = "Changed"
    public.pop()
    assert await public_recipes.refresh("shelf") == 2 and await titles() == ["Poêlée de poireaux", "Omelette italienne"]
    await owner.execute("UPDATE public_recipe SET read_at = now() - interval '1 year'")
    await public_recipes.refresh("shelf")
    assert await titles() == ["Changed", "Omelette italienne"]
    assert await owner.fetch("SELECT id FROM public_recipe ORDER BY ref") == ids[:2]
    # A source that suddenly has almost nothing is a broken source.
    public.clear()
    with pytest.raises(ValueError):
        await public_recipes.refresh("shelf")
    assert len(await titles()) == 2


async def test_discover_and_keep(home, public, monkeypatch):  # noqa: F811
    url = f"{home.url}/public-recipes"

    async def search(**body):
        found = await ok(home.web.post(url, json=body))
        return {r["title"]: r for r in found["recipes"]}, found

    assert set((await search())[0]) == {"Poêlée de poireaux", "Omelette italienne"}
    assert set((await search(kind="dessert"))[0]) == {"Gâteau au chocolat"} and len((await search(kind="any"))[0]) == 3
    assert set((await search(words=["oeufs"]))[0]) == {"Omelette italienne"} == set((await search(words=["Italienne"], max_minutes=10))[0])
    assert (await search(skip=2))[0] == {}
    # An allergy hides, and says so.
    me = (await ok(home.web.get("/api/me")))["id"]
    await ok(home.web.put(f"{home.url}/people/{me}", json={"allergens": ["eggs"]}))
    found, raw = await search()
    assert set(found) == {"Poêlée de poireaux"} and raw["removed"] == 1

    poelee = found["Poêlée de poireaux"]["id"]
    seen = await ok(home.web.get(f"{url}/{poelee}"))
    assert seen["lines"] == ["3 poireaux", "1 oignon"] and seen["kept"] is None and seen["verdicts"][0]["status"] == "not_found"
    kept = (await ok(home.web.post(f"{url}/{poelee}/keep")))["id"]
    assert (await ok(home.web.post(f"{url}/{poelee}/keep")))["id"] == kept
    ours = await ok(home.web.get(f"{home.url}/recipes/{kept}"))
    assert ours["source_url"] == "https://example.org/1" and ours["steps"] == ["Cuire."] and ours["ingredients"][0]["food"] == "poireau"
    assert (await search())[0]["Poêlée de poireaux"]["kept"] == kept
    assert (await home.web.get(f"{url}/{uuid.uuid4()}")).status_code == 404 == (await home.web.post(f"{url}/{uuid.uuid4()}/keep")).status_code

    # Without steps they are read on the site; when it does not answer, the rest is kept.
    async def silent(_):
        raise FetchError("down")

    monkeypatch.setattr("api.recipes.fetch_page", silent)
    omelette = next(r["id"] for r in (await ok(home.web.post(url, json={"kind": "any"})))["recipes"] if r["title"].startswith("Poêlée"))
    assert omelette == poelee
    await ok(home.web.delete(f"{home.url}/people/{me}"))
    omelette = (await search())[0]["Omelette italienne"]["id"]
    ours = await ok(home.web.get(f"{home.url}/recipes/{(await ok(home.web.post(f'{url}/{omelette}/keep')))['id']}"))
    assert ours["steps"] == [] and len(ours["ingredients"]) == 2 and discover.PAGE


async def test_discover_filters(home, public):  # noqa: F811
    me = (await ok(home.web.get("/api/me")))["id"]
    await ok(home.web.put(f"{home.url}/people/{me}", json={"allergens": ["milk"], "diets": ["vegan"], "dislikes": ["poireau"]}))

    async def look(**body):
        found = await ok(home.web.post(f"{home.url}/public-recipes", json={"kind": "any", **body}))
        return {r["title"]: codes(r) for r in found["recipes"]}

    assert set(await look()) == {"Poêlée de poireaux", "Gâteau au chocolat"} and "dislikes" in (await look())["Poêlée de poireaux"]
    # Parmesan is milk: putting diets aside does not bring the omelette back.
    assert "Omelette italienne" not in await look(diets=False)
    await ok(home.web.put(f"{home.url}/people/{me}", json={"diets": ["vegan"], "dislikes": ["poireau"]}))
    assert "Omelette italienne" in await look(diets=False) and "Omelette italienne" not in await look(diets=False, diet_for_all="vegan")
    assert "dislikes" not in (await look(tastes=False))["Poêlée de poireaux"]
    assert set(await look(diets=False, cuisines=["italian"])) == {"Omelette italienne"}
    assert set(await look(foods=["poireau"])) == {"Poêlée de poireaux"}


async def test_ideas_use_public_recipes(home, public):  # noqa: F811
    found, _ = await ask(home)
    assert set(found) == {"Poêlée de poireaux", "Omelette italienne"}
    assert found["Omelette italienne"]["kind"] == "public" and "new_recipe" in codes(found["Omelette italienne"])
    assert (await ask(home, known=True))[0] == {} == (await ask(home, where="out"))[0]
    await ok(home.web.post(f"{home.url}/public-recipes/{found['Omelette italienne']['public_id']}/keep"))
    found, _ = await ask(home)  # ours now, and there once
    assert found["Omelette italienne"]["kind"] == "recipe" and len(found) == 2


async def test_filters_over_tastes(home):  # noqa: F811
    me = (await ok(home.web.get("/api/me")))["id"]
    await ok(home.web.put(f"{home.url}/people/{me}", json={
        "allergens": ["peanuts"], "diets": ["vegetarian"], "dislikes": ["poireau"], "cuisines": ["italian"]}))
    await new_recipe(home.web, home.id, "Poireaux au jambon", ingredients=["3 poireaux", "4 tranches de jambon"])
    await new_recipe(home.web, home.id, "Risotto", ingredients=["300 g de riz", "1 oignon"])
    await new_recipe(home.web, home.id, "Poulet cacahuètes", ingredients=["1 poulet", "100 g de cacahuètes"])
    for name, cuisine in (("Luigi", "italian"), ("Hanoi", "vietnamese")):
        await ok(home.web.post(f"{home.url}/places", json={"name": name, "cuisine": [cuisine]}))
    found, _ = await ask(home, people=[me])
    assert set(found) == {"Risotto", "Luigi", "Hanoi"} and "cuisine" in codes(found["Luigi"])
    # Diets aside, the ham is back. The peanuts never are.
    found, _ = await ask(home, people=[me], diets=False)
    assert "Poireaux au jambon" in found and "Poulet cacahuètes" not in found and "dislikes" in codes(found["Poireaux au jambon"])
    found, _ = await ask(home, people=[me], diets=False, tastes=False)
    assert "dislikes" not in codes(found["Poireaux au jambon"]) and "cuisine" not in codes(found["Luigi"])
    found, raw = await ask(home, people=[me], cuisines=["italian"])
    assert set(found) == {"Risotto", "Luigi"} and raw["removed"]["not_asked"] == 3
    assert set((await ask(home, foods=["poireau"], where="home"))[0]) == {"Poireaux au jambon"}
    assert set((await ask(home, diet_for_all="vegetarian", where="home"))[0]) == {"Risotto"}
    assert (await home.web.post(f"{home.url}/tonight", json={"at": tonight_at(), "diet_for_all": "x"})).status_code == 422


async def test_unknown_hours_come_after(home, tmp_path):  # noqa: F811
    import osm
    from test_places import KNOWN

    lines = KNOWN.strip().split("\n")
    (tmp_path / "places.csv").write_text("\n".join(lines), encoding="utf-8-sig")
    await osm.load(tmp_path / "places.csv")
    async with osm.db.system_tx() as conn:
        await conn.execute("INSERT INTO osm_place (id, name, search, kind, lat, lon) VALUES ('node/77', 'Mystère', 'mystere', 'restaurant', 45.76, 4.835)")
    found, _ = await ask(home, lat=45.76, lon=4.835, max_distance=500)
    assert list(found) == ["Le Petit Zinc", "Mystère"] and "hours_unknown" in codes(found["Mystère"])
    assert len((await ask(home, lat=45.76, lon=4.835, max_distance=500, known=True))[0]) == 0
    async with osm.db.system_tx() as conn:
        await conn.execute("DELETE FROM osm_place WHERE id = 'node/77'")


async def test_usual_items(home):  # noqa: F811
    async def usual():
        return {u["name"] or u["food"]: u["food"] for u in (await home.state())["usual"]}

    eggs = change("item.add", item=new(), name="12 œufs")
    state = await home.send(eggs, change("item.add", item=new(), name="Sacs poubelle"))
    assert [u["name"] for u in state["usual"]] == ["12 œufs", "Sacs poubelle"] and state["usual"][0]["food"] == "oeuf"
    # Bought, taken off, written again with another amount: still one thing.
    await home.send(change("item.tick", item=eggs["item"], done=True), change("item.clear", items=[eggs["item"]]))
    await home.send(change("item.add", item=new(), name="6 oeufs"), change("item.add", item=new(), name="6 oeufs"))
    assert await usual() == {"6 oeufs": "oeuf", "Sacs poubelle": None}
    # What came from a recipe counts once bought.
    recipe = await new_recipe(home.web, home.id, ingredients=["3 poireaux"], servings=2)
    await home.send(change("plan.add", entry=new(), day=day(0), meal="dinner", kind="recipe", recipe_id=recipe))
    leeks = next(i for i in (await home.shop())["items"] if i["food"] == "poireau")
    assert "poireau" not in await usual()
    state = await home.send(change("item.tick", item=leeks["id"], done=True))
    assert (await usual())["poireau"] == "poireau"
    key = next(u["key"] for u in state["usual"] if u["name"] == "Sacs poubelle")
    await home.send(change("usual.forget", key=key))
    assert "Sacs poubelle" not in await usual()


def test_the_title_counts_too():
    from diet import check, dish

    def status(title, *lines, **person):
        verdict = check(dish(public_recipes.read_lines(list(lines)), title), {"allergens": [], "allergy_foods": [], "diets": [], **person})
        return verdict["status"], [b for c in verdict["contains"] for b in c["because"]]

    assert status("Gâteau aux noix", "200 g de farine", allergens=["nuts"]) == ("contains", ["Gâteau aux noix"])
    assert status("Poisson au guazzetto", "2 gousses d'ail", diets=["vegetarian"])[0] == "contains"
    assert status("Rôti de bœuf", "1 oignon", allergy_foods=["boeuf"])[0] == "contains"
    assert status("Gâteau sans œufs", "200 g de farine", allergens=["eggs"])[0] == "not_found"
    assert status("Boulettes de bœuf végétales", "200 g de lentilles", diets=["vegetarian"])[0] == "not_found"
