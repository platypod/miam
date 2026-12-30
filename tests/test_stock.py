"""What is at home: filled by shopping, emptied by cooking, never pretending to be exact."""

from datetime import date, timedelta

import ingredients
import shopping
from helpers import new_recipe
from test_week import by_food, change, home, meal, new  # noqa: F401 (home is a fixture)


def day(n: int) -> str:
    return str(date.today() + timedelta(days=n))


def add(name, **fields) -> dict:
    return change("stock.add", stock=new(), name=name, **fields)


async def buy(home, name) -> str:
    item = new()
    await home.send(change("item.add", item=item, name=name), change("item.tick", item=item, done=True))
    return item


def test_every_food_has_a_place():
    assert ingredients.keeping("boeuf-hache") == ("fridge", 1)
    assert ingredients.keeping("farine") == ("pantry", None)
    assert ingredients.keeping("glace")[0] == "freezer"
    assert ingredients.keeping(None) == ("pantry", None)
    for food in ingredients.foods():
        place, days = ingredients.keeping(food)
        assert place in ("fridge", "freezer", "pantry") and (days is None or 0 < days <= 365), food
        # Fresh meat and fish are never given long.
        if ingredients.foods()[food].aisle in ("meat", "fish"):
            assert days and days <= 30, food


def test_enough():
    assert shopping.enough([(None, None)], [(3, None)])
    assert shopping.enough([(1, "kg")], [(250, "g"), (0.5, "kg")])
    assert not shopping.enough([(200, "g")], [(250, "g")])
    assert not shopping.enough([(2, "jar")], [(250, "g")])  # cannot tell: better to ask
    assert not shopping.enough([], [(None, None)])


async def test_ticking_fills_the_stock_and_unticking_empties_it(home):  # noqa: F811
    item = await buy(home, "2 kg de pommes")
    stock = (await home.state())["stock"]
    assert [(s["id"], s["food"], s["place"], s["quantity"], s["unit"]) for s in stock] == [
        (item, "pomme", "pantry", 2, "kg")]
    assert stock[0]["estimated"] and day(13) <= stock[0]["expires_on"] <= day(15)
    assert (await home.send(change("item.tick", item=item, done=False)))["stock"] == []
    # Emptying the basket keeps what was bought. What is no food never enters.
    await home.send(change("item.tick", item=item, done=True), change("item.clear", items=[item]))
    await buy(home, "papier toilette")
    assert len((await home.state())["stock"]) == 1
    # Eaten, then the same tick arrives again: it does not come back.
    late = await buy(home, "lait")
    await home.send(change("stock.remove", stock=late))
    assert [s["food"] for s in (await home.send(change("item.tick", item=late, done=True)))["stock"]] == ["pomme"]


async def test_what_keeps_for_long_stays_one_line(home):  # noqa: F811
    await home.send(add("200 g de farine"))
    await buy(home, "farine")
    stock = (await home.state())["stock"]
    assert [(s["food"], s["quantity"], s["expires_on"]) for s in stock] == [("farine", None, None)]
    await buy(home, "yaourt")
    await buy(home, "yaourt")  # two dates, two lines
    assert len((await home.state())["stock"]) == 3


async def test_an_amount_from_the_plan_is_not_an_amount_at_home(home):  # noqa: F811
    recipe = await new_recipe(home.web, home.id, "Quiche", servings=4, ingredients=["20 cl de crème", "3 oeufs"])
    await home.send(meal(kind="recipe", recipe_id=recipe))
    state = await home.shop()
    state = await home.send(change("item.tick", item=by_food(state)["oeuf"]["id"], done=True))
    assert [(s["food"], s["quantity"]) for s in state["stock"]] == [("oeuf", None)]


async def test_the_list_knows_what_is_at_home(home):  # noqa: F811
    recipe = await new_recipe(home.web, home.id, "Quiche", servings=4, ingredients=[
        "20 cl de crème", "3 oeufs", "200 g de lardons", "100 g de gruyère"])
    await home.send(add("crème"), add("2 oeufs"), add("500 g de lardons"), meal(kind="recipe", recipe_id=recipe))
    have = {n["food"]: n["have"] for n in (await home.preview())["needs"]}
    assert have == {"creme": True, "oeuf": False, "lardon": True, "gruyere": False}


async def test_edits_touch_only_what_they_say(home):  # noqa: F811
    ham = add("jambon", expires_on=day(4), estimated=False)
    state = await home.send(ham)
    assert (state["stock"][0]["expires_on"], state["stock"][0]["estimated"]) == (day(4), False)
    state = await home.send(change("stock.set", stock=ham["stock"], quantity=3, unit="slice"),
                            change("stock.set", stock=ham["stock"], place="freezer", expires_on=day(90), estimated=True))
    s = state["stock"][0]
    assert (s["quantity"], s["unit"], s["place"], s["expires_on"], s["estimated"], s["food"]) == (
        3, "slice", "freezer", day(90), True, "jambon")
    state = await home.send(change("stock.set", stock=ham["stock"], quantity=None, unit=None, name="jambon de Bayonne"))
    s = state["stock"][0]
    assert (s["quantity"], s["name"], s["place"]) == (None, "jambon de Bayonne", "freezer")
    bad = [change("stock.set", stock=ham["stock"], place=None), change("stock.set", stock=ham["stock"], unit="furlong"),
           add("x", quantity=-1)]
    assert len((await home.send(*bad))["refused"]) == 3


async def test_leftovers(home):  # noqa: F811
    recipe = await new_recipe(home.web, home.id, "Lasagnes au boeuf", servings=4, ingredients=["500 g de boeuf haché"])
    cooked = meal(kind="recipe", recipe_id=recipe)
    left = add("Lasagnes au boeuf", leftover=True, recipe_id=recipe, portions=2)
    frozen = add("Lasagnes au boeuf", leftover=True, place="freezer", portions=1)
    state = await home.send(cooked, change("plan.cooked", entry=cooked["entry"], cooked=True), left, frozen)
    assert state["entries"][0]["cooked"] and (await home.preview())["entries"] == []  # nothing left to buy for it
    by_place = {s["place"]: s for s in state["stock"]}
    assert by_place["fridge"]["expires_on"] <= day(3) and by_place["fridge"]["recipe_id"] == recipe
    assert by_place["freezer"]["expires_on"] > day(80)
    assert {s["food"] for s in state["stock"]} == {None}  # leftovers of beef are not beef to cook

    lunch = meal(kind="leftover", title="Lasagnes au boeuf", stock=left["stock"], day=day(1))
    state = await home.send(lunch)
    assert state["entries"][-1]["stock_id"] == left["stock"]
    state = await home.send(change("stock.remove", stock=left["stock"]))
    assert state["entries"][-1]["stock_id"] is None and state["entries"][-1]["title"] == "Lasagnes au boeuf"
