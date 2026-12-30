"""Allergies, Tonight? and votes."""

import csv
from datetime import UTC, date, datetime, timedelta

import pytest

import diet
import ingredients
import suggest
from helpers import client, invite, link, new_household, new_recipe, ok, sign_in
from test_stock import add, day
from test_week import change, home, meal  # noqa: F401 (home is a fixture)

NOBODY = {f: [] for f in ("allergens", "allergy_foods", "diets", "dislikes", "likes", "cuisines")}


def dish(*raws) -> diet.Dish:
    return diet.dish({"raw": r, "status": (line := ingredients.read(r)).status, "food": line.food} for r in raws)


def verdict(raws, **person) -> tuple:
    found = diet.check(dish(*raws), {**NOBODY, **person})
    return found["status"], [c["what"] for c in found["contains"]], [c["what"] for c in found["check"]]


# ------------------------------------------------------------- allergies


def test_every_food_is_classified():
    """A food added to foods.csv must be looked at here too: silence would read as "nothing in it"."""
    with (ingredients.DATA / "contents.csv").open(encoding="utf-8") as file:
        rows = [ingredients.slug(r["food"]) for r in csv.DictReader(file, delimiter=";")]
    assert sorted(rows) == sorted(ingredients.foods())
    for food in ingredients.foods().values():
        contains, may = diet.contents(food.id)
        assert contains | may <= diet.CODES, food
        if food.aisle == "meat":
            assert "meat" in contains, food
        if food.aisle == "fish":
            assert contains & {"fish", "crustaceans", "molluscs"}, food
        if food.aisle == "alcohol":
            assert "alcohol" in contains, food
    assert diet.contents("unheard-of")[1] == diet.CODES


@pytest.mark.parametrize("raws, person, status", [
    (["20 cl de crème"], {"allergens": ["milk"]}, "contains"),
    (["200 g de riz", "1 courgette"], {"allergens": ["milk", "gluten", "nuts"]}, "not_found"),
    # Lost when the line is read as a food, or ready-made: never "not found".
    (["2 cuillères à soupe d'huile d'arachide"], {"allergens": ["peanuts"]}, "contains"),
    (["1 pâte feuilletée pur beurre"], {"allergens": ["milk"]}, "contains"),
    (["huile"], {"allergens": ["peanuts"]}, "check"),
    (["1 cube de bouillon"], {"allergens": ["celery"]}, "check"),
    (["100 g de chocolat noir"], {"allergens": ["nuts"]}, "check"),
    (["1 bidule du chef"], {"allergens": ["milk"]}, "check"),
    ([], {"allergens": ["milk"]}, "check"),
    (["Pour la pâte :"], {"allergens": ["milk"]}, "check"),
    # An amount, not a nut; and an opposite.
    (["1 noix de beurre"], {"allergens": ["nuts"]}, "not_found"),
    (["1 noisette de beurre", "1 cuillère de curry jaune"], {"allergens": ["nuts", "eggs"]}, "not_found"),
    (["6 noix de saint-jacques"], {"allergens": ["nuts"]}, "not_found"),
    (["1 noix de coco"], {"allergens": ["nuts"]}, "not_found"),
    (["50 g de cerneaux de noix"], {"allergens": ["nuts"]}, "contains"),
    (["6 noix"], {"allergens": ["nuts"]}, "check"),
    (["200 g de riz sans soja"], {"allergens": ["soy"]}, "not_found"),
    # Outside the 14.
    (["3 kiwis"], {"allergy_foods": ["kiwi"]}, "contains"),
    (["100 g de tomates cerises"], {"allergy_foods": ["tomate"]}, "check"),
    (["1 pot de confiture"], {"allergy_foods": ["fraise"]}, "check"),
    (["500 g de pommes de terre"], {"allergy_foods": ["pomme"]}, "not_found"),
    # Diets.
    (["200 g de lardons"], {"diets": ["no_pork"]}, "contains"),
    (["2 oeufs", "1 yaourt"], {"diets": ["vegetarian"]}, "not_found"),
    (["2 oeufs"], {"diets": ["vegan"]}, "contains"),
    (["1 filet de saumon"], {"diets": ["pescatarian"]}, "not_found"),
    (["1 filet de saumon"], {"diets": ["vegetarian"]}, "contains"),
    (["10 cl de vin blanc"], {"diets": ["no_alcohol"]}, "contains"),
    (["4 feuilles de gélatine"], {"diets": ["vegetarian"]}, "contains"),
])
def test_verdicts(raws, person, status):
    assert verdict(raws, **person)[0] == status


def test_nothing_ever_says_safe():
    assert verdict(["1 oeuf", "1 truc"], allergens=["eggs", "milk"]) == ("contains", ["eggs"], [])
    found = diet.check(dish("1 oeuf", "1 truc"), {**NOBODY, "allergens": ["milk"]})
    assert found["status"] == "check" and found["unread"] == ["1 truc"]


# ---------------------------------------------------------------- people


async def test_people(app, provider, home):  # noqa: F811
    me = (await ok(home.web.get("/api/me")))["id"]
    url = f"{home.url}/people"
    assert [(p["name"], p["guest"], p["filled"]) for p in await ok(home.web.get(url))] == [("ana", False, False)]
    await ok(home.web.put(f"{url}/{me}", json={"allergens": ["milk", "milk"], "likes": ["ail"]}))
    guest = (await ok(home.web.post(url, json={"name": "Bo", "diets": ["vegan"]})))["id"]
    everyone = await ok(home.web.get(url))
    assert [(p["name"], p["guest"], p["filled"], p["allergens"]) for p in everyone] == [
        ("ana", False, True, ["milk"]), ("Bo", True, True, [])]
    for bad in ({"allergens": ["love"]}, {"diets": ["none"]}, {"likes": ["unheard-of"]}):
        assert (await home.web.put(f"{url}/{me}", json=bad)).status_code == 422
    assert (await home.web.post(url, json={"name": " "})).status_code == 422
    recipe = await new_recipe(home.web, home.id, "Gratin", ingredients=["20 cl de crème"])
    who = await ok(home.web.get(f"{home.url}/recipes/{recipe}/people"))
    assert [(w["person"], w["status"], w["contains"][0]["because"]) for w in who] == [
        ("ana", "contains", ["20 cl de crème"]), ("Bo", "contains", ["20 cl de crème"])]

    # Whoever leaves takes their profile away.
    cleo = await sign_in(app, provider, "cleo")
    await ok(cleo.post("/api/invitations/accept", json={"token": await invite(home.web, home.id, "member")}))
    cleo_id = (await ok(cleo.get("/api/me")))["id"]
    await ok(cleo.put(f"{url}/{cleo_id}", json={"allergens": ["nuts"]}))
    await ok(cleo.delete(f"{home.url}/members/{cleo_id}"))
    assert [p["name"] for p in await ok(home.web.get(url))] == ["ana", "Bo"]
    assert (await home.web.put(f"{url}/{cleo_id}", json={})).status_code == 404
    await ok(home.web.delete(f"{url}/{guest}"))
    await ok(home.web.delete(f"{url}/{me}"))
    assert [(p["name"], p["filled"]) for p in await ok(home.web.get(url))] == [("ana", False)]


# --------------------------------------------------------------- Tonight?


def test_meals_and_cakes():
    assert suggest.is_meal([], ["lardon", "miel"]) and suggest.is_meal([], ["riz", "courgette"])
    assert not suggest.is_meal([], ["farine", "sucre", "oeuf", "beurre"])
    assert suggest.is_meal(["plat"], ["sucre"]) and not suggest.is_meal(["dessert"], ["ail"])


def test_both_sides_appear():
    def options(kind, n, score):
        out = [suggest.Option(f"{kind}{i}", kind, f"{kind}{i}") for i in range(n)]
        for o in out:
            o.score = score
        return out

    def sides(home, out):
        chosen = suggest.choose(options("recipe", home, 100) + options("place", out, 0), date.today())
        return sum(o.home for o in chosen), sum(not o.home for o in chosen)

    assert sides(9, 9) == (2, 2)
    assert sides(9, 1) == (3, 1) and sides(1, 9) == (1, 3)
    assert sides(9, 0) == (4, 0) and sides(0, 2) == (0, 2) and sides(0, 0) == (0, 0)


def tonight_at(hour=20) -> str:
    return datetime.combine(date.today(), datetime.min.time(), UTC).replace(hour=hour).isoformat()


async def ask(home, **body):  # noqa: F811
    found = await ok(home.web.post(f"{home.url}/tonight", json={"at": tonight_at(), **body}))
    return {o["title"]: o for o in found["options"]}, found


def codes(option) -> dict:
    return {r["code"]: r for r in option["reasons"]}


async def test_tonight(home):  # noqa: F811
    me = (await ok(home.web.get("/api/me")))["id"]
    guest = (await ok(home.web.post(f"{home.url}/people", json={"name": "Bo", "allergens": ["eggs"], "likes": ["poireau"]})))["id"]
    fondue = await new_recipe(home.web, home.id, "Fondue de poireaux", prep_minutes=25, servings=2,
                              ingredients=["3 poireaux", "20 cl de crème"])
    quiche = await new_recipe(home.web, home.id, "Quiche", cook_minutes=90, ingredients=["3 oeufs", "200 g de lardons"])
    await new_recipe(home.web, home.id, "Gâteau", ingredients=["200 g de sucre", "3 oeufs"])
    for name, more in (("Le Petit Zinc", {"favourite": True, "rating": 5, "lat": 45.76, "lon": 4.835}),
                       ("Loin", {"lat": 48.85, "lon": 2.35}),
                       ("Fermé", {"lat": 45.76, "lon": 4.835, "opening_hours": "Mo-Su off"})):
        place = (await ok(home.web.post(f"{home.url}/places", json={"name": name, **more})))["id"]
        if name == "Le Petit Zinc":
            zinc = place
    await home.send(add("3 poireaux", expires_on=day(1)), add("crème"))

    found, raw = await ask(home, people=[me, guest], lat=45.761, lon=4.835)
    # The egg allergy removes the quiche; the cake is no dinner; one place is far, one closed.
    assert set(found) == {"Fondue de poireaux", "Le Petit Zinc"}
    assert raw["removed"] == {"allergy": 1, "not_a_meal": 1, "far": 1, "closed": 1} and not raw["more"]
    why = codes(found["Fondue de poireaux"])
    assert why["uses_soon"]["foods"] == ["poireau"] and why["minutes"]["n"] == 25 and "all_home" in why
    assert why["likes"]["people"] == ["Bo"] and found["Fondue de poireaux"]["warnings"] == []
    zinc_why = codes(found["Le Petit Zinc"])
    assert zinc_why["near"]["metres"] == 111 and {"favourite", "rating", "hours_unknown"} <= set(zinc_why)
    assert found["Le Petit Zinc"]["warnings"] == [{"person": "Bo", "status": "ask"}]

    # Without Bo the quiche is back, unless there is no time. What was seen makes room.
    assert "Quiche" in (await ask(home, people=[me]))[0]
    found, raw = await ask(home, people=[me], max_minutes=30, where="home")
    assert set(found) == {"Fondue de poireaux"} and raw["removed"]["time"] == 1
    found, _ = await ask(home, people=[me], where="home", seen=[f"recipe:{fondue}"])
    assert set(found) == {"Quiche"} and codes(found["Quiche"])["missing"]["n"] == 2
    # Someone we do not know may have an allergy: refused, not ignored.
    assert (await home.web.post(f"{home.url}/tonight", json={"at": tonight_at(), "people": [zinc]})).status_code == 404
    assert (await home.web.post(f"{home.url}/tonight", json={"at": "2026-01-01T20:00:00"})).status_code == 422

    # Eaten yesterday, and what a visit cost.
    cooked = meal(kind="recipe", recipe_id=quiche, day=day(-1))
    await home.send(cooked)
    assert codes((await ask(home, people=[me]))[0]["Quiche"])["recent"]["date"] == day(-1)
    await ok(home.web.post(f"{home.url}/places/{zinc}/visits", json={"visited_on": day(-60), "people": ["a", "b"], "total": 80}))
    found, _ = await ask(home, people=[me])
    assert codes(found["Le Petit Zinc"])["price"]["n"] == 40 and codes(found["Le Petit Zinc"])["long_ago"]["date"] == day(-60)
    found, raw = await ask(home, people=[me], budget=30)
    assert "Le Petit Zinc" not in found and raw["removed"]["budget"] == 1


async def test_tonight_leftovers(home):  # noqa: F811
    me = (await ok(home.web.get("/api/me")))["id"]
    await ok(home.web.put(f"{home.url}/people/{me}", json={"allergens": ["milk"]}))
    lasagna = await new_recipe(home.web, home.id, "Lasagnes", ingredients=["1 mozzarella"])
    await home.send(add("Lasagnes", leftover=True, recipe_id=lasagna, portions=2), add("Soupe", leftover=True, expires_on=day(0)),
                    add("Vieux riz", leftover=True, expires_on=day(-1)))
    found, _ = await ask(home, people=[me])
    # No recipe: we cannot tell. Past its date: never proposed.
    assert set(found) == {"Soupe"} and found["Soupe"]["warnings"][0]["status"] == "check"
    assert "expires" in codes(found["Soupe"])
    assert set((await ask(home))[0]) == {"Soupe", "Lasagnes"}


async def test_tonight_finds_new_places(home, tmp_path):  # noqa: F811
    import osm
    from test_places import KNOWN

    (tmp_path / "places.csv").write_text(KNOWN, encoding="utf-8-sig")
    await osm.load(tmp_path / "places.csv")
    found, _ = await ask(home, lat=45.76, lon=4.835, max_distance=500)
    # Open for sure: the others are closed, or of unknown hours.
    assert set(found) == {"Le Petit Zinc"} and found["Le Petit Zinc"]["found"]["osm_id"] == "node/1"
    await ok(home.web.post(f"{home.url}/places", json={"name": "Le Petit Zinc", "osm_id": "node/1", "lat": 45.76, "lon": 4.835}))
    found, _ = await ask(home, lat=45.76, lon=4.835, max_distance=500)
    assert found["Le Petit Zinc"]["place_id"]


async def test_tonight_with_a_shared_recipe(app, provider, home):  # noqa: F811
    other = await sign_in(app, provider, "other")
    theirs = await new_household(other, "Ailleurs")
    await link(other, theirs, home.web, home.id)
    recipe = await new_recipe(other, theirs, "Curry partagé", ingredients=["1 poulet"])
    assert (await ask(home))[0] == {}
    await ok(other.put(f"/api/h/{theirs}/recipes/{recipe}/shares/{home.id}"))
    assert set((await ask(home))[0]) == {"Curry partagé"}


# ----------------------------------------------------------------- votes


async def new_vote(home, *titles, **fields) -> dict:  # noqa: F811
    made = await ok(home.web.post(f"{home.url}/votes", json={
        "title": "On mange quoi ?", "day": day(0), "meal": "dinner",
        "options": [{"kind": "text", "title": t} for t in titles], **fields}), 201)
    return await ok(home.web.get(f"{home.url}/votes/{made['id']}")) | {"id": made["id"]}


async def test_a_guest_votes(app, home):  # noqa: F811
    recipe = await new_recipe(home.web, home.id, "Quiche")
    vote = await new_vote(home, options=[{"kind": "recipe", "title": "Quiche", "recipe_id": recipe},
                                         {"kind": "text", "title": "Pizza"}, {"kind": "text", "title": "Sushi"}])
    token, (quiche, pizza, sushi) = vote["url"].split("#")[1], [o["id"] for o in vote["options"]]
    assert vote["open"] and vote["leading"] == [] and vote["options"][0]["recipe_id"] == recipe

    async def cast(who, a, b, c, status=200):
        # No account, no cookie: only the link.
        answer = await client(app).post("/api/vote/cast", json={
            "token": token, "voter": who * 10, "name": who, "marks": {quiche: a, pizza: b, sushi: c}})
        assert answer.status_code == status, answer.text
        return answer.json()

    seen = await ok(client(app).post("/api/vote/open", json={"token": token}))
    assert seen["mine"] is None and [o["title"] for o in seen["options"]] == ["Quiche", "Pizza", "Sushi"]
    # A voter learns no id of ours, nor the household.
    assert set(seen["options"][0]) == {"id", "title", "yes", "ok", "no"} and recipe not in str(seen)

    assert (await cast("Bob", "ok", "yes", "yes"))["leading"] == [pizza, sushi]
    seen = await cast("Zoe", "ok", "ok", "no")
    assert seen["leading"] == [pizza] and seen["voters"] == ["Bob", "Zoe"]
    # Changes their mind: still two voters. Everything refused: no winner.
    seen = await cast("Bob", "no", "no", "yes")
    assert seen["voters"] == ["Bob", "Zoe"] and seen["leading"] == []
    assert (await ok(client(app).post("/api/vote/open", json={"token": token, "voter": "Bob" * 10})))["mine"]["marks"][sushi] == "yes"

    bad = {"token": token, "voter": "x" * 30, "name": "x"}
    assert (await client(app).post("/api/vote/cast", json={**bad, "marks": {quiche: "yes"}})).status_code == 422
    assert (await client(app).post("/api/vote/cast", json={**bad, "token": "nope", "marks": {quiche: "yes"}})).status_code == 404

    await ok(home.web.post(f"{home.url}/votes/{vote['id']}/close"))
    await cast("Late", "yes", "yes", "yes", 409)
    assert not (await ok(client(app).post("/api/vote/open", json={"token": token})))["open"]
    listed = await ok(home.web.get(f"{home.url}/votes"))
    assert [(v["open"], v["voters"]) for v in listed] == [(False, 2)]
    await ok(home.web.delete(f"{home.url}/votes/{vote['id']}"))
    assert (await client(app).post("/api/vote/open", json={"token": token})).status_code == 404


async def test_an_old_link_opens_nothing(app, home, owner):  # noqa: F811
    vote = await new_vote(home, "a", "b")
    token = vote["url"].split("#")[1]
    await owner.execute("UPDATE vote SET closes_at = now() - interval '3 days', expires_at = now() - interval '1 day'")
    assert (await client(app).post("/api/vote/open", json={"token": token})).json() == {"detail": "vote_over"}
    # The household still reads it, then it is forgotten.
    assert (await ok(home.web.get(f"{home.url}/votes")))[0]["open"] is False
    await owner.execute("UPDATE vote SET closes_at = now() - $1::interval", timedelta(days=31))
    await new_vote(home, "c", "d")
    assert len(await ok(home.web.get(f"{home.url}/votes"))) == 1


async def test_a_vote_needs_a_choice(home):  # noqa: F811
    for titles in (["a"], ["a", "A "], [str(n) for n in range(11)]):
        body = {"title": "x", "day": day(0), "meal": "lunch", "options": [{"kind": "text", "title": t} for t in titles]}
        assert (await home.web.post(f"{home.url}/votes", json=body)).status_code == 422
