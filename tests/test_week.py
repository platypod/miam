"""The plan and the shopping list, on several phones, some of them offline."""

import asyncio
import uuid
from datetime import date, timedelta

import pytest

import live
import shopping
from helpers import link, new_household, new_recipe, ok, sign_in

TODAY = date.today()


def new() -> str:
    return str(uuid.uuid4())


def change(type_, **fields) -> dict:
    return {"id": new(), "type": type_, **fields}


def meal(**fields) -> dict:
    return change("plan.add", **{"entry": new(), "day": str(TODAY), "meal": "dinner", "kind": "text", **fields})


@pytest.fixture
async def home(app, provider):
    browser = await sign_in(app, provider, "ana")
    household = await new_household(browser, "Maison")

    class Home:
        url = f"/api/h/{household}"
        id = household
        web = browser

        async def send(self, *changes):
            return await ok(browser.post(f"{self.url}/week/sync", json={"changes": list(changes)}))

        async def state(self):
            return await ok(browser.get(f"{self.url}/week"))

        async def preview(self, **params):
            return await ok(browser.get(f"{self.url}/week/needs", params={"start": str(TODAY), **params}))

        async def shop(self, **body):
            entries = (await self.preview())["entries"]
            return await ok(browser.post(f"{self.url}/week/needs", json={"entries": entries, **body}))

    return Home()


def by_food(state) -> dict:
    return {i["food"] or i["name"]: i for i in state["items"]}


def amounts(item) -> list:
    return [(a["quantity"], a["unit"]) for a in item["amounts"]]


# --------------------------------------------------------------- adding up


def test_total():
    def total(*parts):
        return [(t["quantity"], t["unit"]) for t in shopping.total(parts)]

    assert total((800, "g"), (0.5, "kg")) == [(1.3, "kg")]
    assert total((20, "cl"), (1, "dl"), (0.5, "l")) == [(80, "cl")]
    assert total((5, "ml"),) == [(5, "ml")]
    assert total((2, None), (1, None)) == [(3, None)]
    # Never converted: we do not know how much a pot holds.
    assert total((200, "g"), (2, "jar")) == [(200, "g"), (2, "jar")]
    assert total((None, None)) == []
    assert total((1, "x")) == [] and total((1, "x"), (0.5, "x")) == [(1.5, "x")]


# ------------------------------------------------------------ plan to list


async def test_from_plan_to_list(home):
    crepes = await new_recipe(home.web, home.id, "Crêpes", servings=4, ingredients=[
        "250 g de farine", "4 oeufs", "1/2 litre de lait", "1 pincée de sel", "10 cl d'eau", "Pour servir :",
        "3 zorglubs frais"])
    cake = await new_recipe(home.web, home.id, "Gâteau", servings=8, ingredients=["1 kg de farine", "2 à 3 oeufs"])
    empty = await new_recipe(home.web, home.id, "Mystère")
    first = meal(kind="recipe", recipe_id=crepes, servings=8)
    await home.send(first, meal(kind="recipe", recipe_id=cake), meal(kind="recipe", recipe_id=empty),
                    meal(kind="leftover", recipe_id=cake),
                    meal(kind="recipe", recipe_id=cake, day=str(TODAY + timedelta(days=30))))
    seen = await home.preview()
    needs = {n["food"] or n["name"]: n for n in seen["needs"]}
    assert seen["empty"] == ["Mystère"] and len(seen["entries"]) == 3
    assert "eau" not in needs
    assert amounts(needs["farine"]) == [(1.5, "kg")] and needs["farine"]["meals"] == ["Crêpes", "Gâteau"]
    assert amounts(needs["oeuf"]) == [(11, None)]
    assert needs["sel"]["staple"] and not needs["farine"]["staple"]
    assert amounts(needs["3 zorglubs frais"]) == [(2, "x")]

    # Someone already wrote eggs down: the plan joins that line.
    await home.send(change("item.add", item=new(), name="oeufs bio"))
    state = await home.shop(skip=["sel"])
    items = by_food(state)
    assert set(items) == {"oeuf", "farine", "lait", "3 zorglubs frais"}
    assert items["oeuf"]["name"] == "oeufs bio" and amounts(items["oeuf"]) == [(11, None)]
    assert items["farine"]["aisle"] == "baking"
    # Not proposed twice, even if two people press the button.
    assert (await home.preview())["needs"] == []
    again = await ok(home.web.post(f"{home.url}/week/needs", json={"entries": seen["entries"]}))
    assert again["items"] == state["items"]

    # Fewer guests, then no crêpes at all.
    state = await home.send(change("plan.edit", entry=first["entry"], day=str(TODAY), meal="lunch", servings=4))
    assert amounts(by_food(state)["farine"]) == [(1.25, "kg")]
    state = await home.send(change("item.tick", item=items["lait"]["id"], done=True),
                            change("plan.delete", entry=first["entry"]))
    items = by_food(state)
    assert set(items) == {"oeuf", "farine", "lait"}  # the milk is bought, the eggs were written by hand
    assert amounts(items["farine"]) == [(1, "kg")] and amounts(items["oeuf"]) == [(3, None)]


async def test_bought_already_makes_a_new_line(home):
    recipe = await new_recipe(home.web, home.id, "Omelette", servings=2, ingredients=["4 oeufs"])
    await home.send(meal(kind="recipe", recipe_id=recipe))
    item = (await home.shop())["items"][0]["id"]
    await home.send(change("item.tick", item=item, done=True), meal(kind="recipe", recipe_id=recipe))
    items = (await home.shop())["items"]
    assert [i["done"] for i in items] == [True, False] and amounts(items[1]) == [(4, None)]


# ------------------------------------------------------- several phones


async def test_a_change_sent_twice_counts_once(home):
    add = change("item.add", item=new(), name="2 kg de pommes")
    state = await home.send(add, add)
    assert [(i["name"], i["food"], i["aisle"]) for i in state["items"]] == [("2 kg de pommes", "pomme", "produce")]
    await home.send(change("item.delete", item=add["item"]))
    # The answer to the first one was lost, so the phone sends it again, later.
    assert (await home.send(add))["items"] == []


async def test_a_tick_survives_an_edit(home):
    item = new()
    await home.send(change("item.add", item=item, name="lait"))
    await home.send(change("item.tick", item=item, done=True))  # in the shop
    state = await home.send(change("item.name", item=item, name="lait entier"))  # late, from home
    assert [(i["name"], i["done"]) for i in state["items"]] == [("lait entier", True)]
    # Emptying the basket spares what was put back meanwhile.
    await home.send(change("item.tick", item=item, done=False))
    assert len((await home.send(change("item.clear", items=[item])))["items"]) == 1
    await home.send(change("item.tick", item=item, done=True))
    assert (await home.send(change("item.clear", items=[item])))["items"] == []
    # Changes to something gone are quietly without effect.
    state = await home.send(change("item.tick", item=item, done=True), change("item.name", item=item, name="x"))
    assert state["items"] == state["refused"] == []


async def test_a_bad_change_does_not_block_the_others(home):
    bad = [change("item.add", item=new(), name=" "), change("nonsense"), {"type": "item.add"},
           meal(kind="recipe", recipe_id=new()), meal(kind="place"), meal(title=None),
           change("item.add", item=new(), name="nul \x00"), meal(title="x", day="2026-13-45")]
    state = await home.send(*bad, change("item.add", item=new(), name="pain"))
    assert [i["name"] for i in state["items"]] == ["pain"] and state["entries"] == []
    assert state["refused"] == [b.get("id") for b in bad]


async def test_plan(home):
    place = (await ok(home.web.post(f"{home.url}/places", json={"name": "Chez Ana"})))["id"]
    party, out = meal(title="Fête"), meal(kind="place", place_id=place, meal="lunch")
    state = await home.send(party, out, meal(title="Vieux", day=str(TODAY - timedelta(days=100))))
    assert {(e["title"], e["kind"], e["meal"]) for e in state["entries"]} == {
        ("Fête", "text", "dinner"), ("Chez Ana", "place", "lunch")}
    tomorrow = str(TODAY + timedelta(days=1))
    state = await home.send(change("plan.edit", entry=party["entry"], day=tomorrow, meal="lunch", title="Anniversaire"))
    assert state["entries"][-1]["day"] == tomorrow and state["entries"][-1]["title"] == "Anniversaire"
    await ok(home.web.delete(f"{home.url}/places/{place}"))
    state = await home.state()
    assert [(e["title"], e["place_id"]) for e in state["entries"]][0] == ("Chez Ana", None)
    # Edited offline after someone removed it: it stays removed.
    await home.send(change("plan.delete", entry=party["entry"]))
    state = await home.send(change("plan.edit", entry=party["entry"], day=tomorrow, meal="lunch"))
    assert len(state["entries"]) == 1


async def test_planning_a_shared_recipe(app, provider, home):
    friend = await sign_in(app, provider, "bo")
    other = await new_household(friend, "Voisins")
    await link(friend, other, home.web, home.id)
    recipe = await new_recipe(friend, other, "Tajine", servings=4, ingredients=["1 kg d'agneau"])
    share = f"/api/h/{other}/recipes/{recipe}/shares/{home.id}"
    await ok(friend.put(share))
    await home.send(meal(kind="recipe", recipe_id=recipe, servings=2))
    assert amounts((await home.shop())["items"][0]) == [(500, "g")]
    # Sharing stops: the plan keeps the title, without a way in.
    await ok(friend.patch(f"/api/h/{other}", json={"name": "Voisins"}))
    await ok(friend.delete(share))
    entry = (await home.state())["entries"][0]
    assert (entry["title"], entry["recipe_id"]) == ("Tajine", None)
    await ok(friend.delete(f"/api/h/{other}/recipes/{recipe}"))
    state = await home.state()
    assert state["entries"][0]["title"] == "Tajine" and len(state["items"]) == 1


# ----------------------------------------------------------- live updates


async def test_open_screens_are_told(home):
    household = uuid.UUID(home.id)
    screen, elsewhere = live.stream(household), live.stream(uuid.uuid4())
    assert "retry" in await anext(screen) and "retry" in await anext(elsewhere)
    await home.send(change("item.add", item=new(), name="pain"))
    assert await asyncio.wait_for(anext(screen), 2) == "data: changed\n\n"
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(anext(elsewhere), 0.1)
    await screen.aclose()
    assert household not in live._open


async def test_stream_ends_so_that_membership_is_checked_again():
    assert [m async for m in live.stream(uuid.uuid4(), lifetime=0.05, heartbeat=0.02)][-1].startswith(":")
    assert not live._open
