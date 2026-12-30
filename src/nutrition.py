"""An estimate of what a portion brings. No database here.

Values are Ciqual's, for raw foods (src/data/README.md). Weights of "1 oignon" or "une
cuillère" are usual ones, so the result is an order of magnitude. What cannot be weighed is
named, and past a third of the recipe there is no figure at all: a total that forgets the
butter is worse than none.
"""

import csv
import re
from collections.abc import Iterable, Mapping
from functools import cache

import ingredients
import names

VALUES = ("kcal", "protein", "carbs", "fat", "fibre")

_G = {"g": 1, "kg": 1000, "mg": 0.001, "oz": 28.35, "lb": 480}  # "livre" is 500 g, "pound" 454
_ML = {"ml": 1, "cl": 10, "dl": 100, "l": 1000, "tbsp": 15, "tsp": 5, "cup": 250, "glass": 150,
       "capful": 5, "ladle": 150, "bottle": 750, "drizzle": 10, "drop": 0.05}
# Grams for one millilitre, when far from the default of its aisle.
_DENSITY = {food: value for value, foods in {
    0.92: "huile huile-d-olive huile-de-sesame huile-de-coco graisse-de-canard beurre",
    0.55: "farine farine-complete farine-de-sarrasin farine-de-riz maizena sucre-glace chapelure",
    0.45: "cacao poudre-d-amande lait-en-poudre levure levure-chimique flocon-d-avoine muesli fromage-rape parmesan gruyere emmental comte",
    0.9: "sucre sucre-roux sucre-vanille riz riz-rond lentille",
    0.75: "semoule boulgour quinoa polenta pois-casse ble sarrasin",
    1.35: "miel sirop-d-erable sirop-d-agave sirop confiture caramel lait-concentre creme-de-marrons",
    1.1: "concentre-de-tomate moutarde ketchup tahini beurre-de-cacahuete pate-a-tartiner miso sauce-soja nuoc-mam",
    1.2: "sel bicarbonate",
    1: "jus-de-fruits lait-de-coco lait-vegetal coulis-de-tomate tomate-en-conserve compote citron citron-vert orange mayonnaise",
}.items() for food in foods.split()}
_DENSITY_OF_AISLE = {"dairy": 1, "drinks": 1, "alcohol": 1, "condiments": 1, "spices": 0.45, "produce": 0.6}

# One "boîte", "tranche"… of a food, in grams of what is eaten.
_PORTIONS = {
    "clove": {"ail": 5},
    "head": {"ail": 50},
    "can": {"tomate-en-conserve": 400, "coulis-de-tomate": 400, "concentre-de-tomate": 70, "mais": 285, "thon": 110,
            "sardine": 95, "pois-chiche": 265, "haricot-rouge": 255, "haricot-blanc": 265, "lentille": 265,
            "lait-de-coco": 400, "champignon": 230, "petit-pois": 280, "haricot-vert": 220},
    "jar": {"yaourt": 125, "creme": 200, "creme-fraiche": 200, "fromage-frais": 150, "mascarpone": 250, "ricotta": 250,
            "pesto": 190, "fromage-blanc": 100},
    "carton": {"creme": 200, "lait-de-coco": 200, "coulis-de-tomate": 200, "lait": 1000, "creme-vegetale": 200},
    "packet": {"levure-chimique": 11, "sucre-vanille": 7.5, "levure": 8, "fromage-rape": 100},
    "slice": {"pain": 35, "pain-de-mie": 25, "pain-d-epices": 25, "brioche": 40, "jambon": 40, "jambon-cru": 15, "bacon": 15,
              "chorizo": 5, "saucisson": 7, "saumon-fume": 35, "raclette": 30, "fromage": 25, "cheddar": 20, "chevre": 15,
              "mozzarella": 25, "emmental": 25, "comte": 25, "gouda": 25, "citron": 8, "orange": 15, "ananas": 80,
              "tomate": 20, "foie-gras": 40, "porc": 130, "veau": 130, "dinde": 25, "poulet": 25},
    "bunch": {"radis": 200, "asperge": 500, "oignon-nouveau": 100, "carotte": 500, "navet": 500, "betterave": 500, "cresson": 150,
              "epinard": 400, "blette": 700},
    "bar": {"beurre": 250, "chocolat-noir": 200, "chocolat-au-lait": 100, "chocolat-blanc": 100, "pate-d-amande": 200},
    "cube": {"chocolat-noir": 8, "chocolat-au-lait": 6, "chocolat-blanc": 6},
    "ball": {"mozzarella": 125, "glace": 50, "pate-a-pizza": 260},
    "roll": {"chevre": 180, "pate-feuilletee": 230, "pate-brisee": 230, "pate-sablee": 230, "pate-a-pizza": 260},
    "sprig": {"celeri": 40, "tomate-cerise": 150, "tomate": 400},
    "cm": {"gingembre": 5},
    "knob": {"beurre": 12, "margarine": 12, "gingembre": 10, "saint-jacques": 25},
}
_ANY = {"pinch": 0.5, "leaf": 0.5, "sprig": 2, "handful": 30, "bunch": 30, "zest": 2, "knob": 10}
_WHOLE = {"poulet": 900, "canard": 1200, "dinde": 2500}
_CUT = re.compile(r"escalope|filet|blanc|cuisse|aile|haut|pilon|magret|morceau|manchon|aiguillette|roti|breast|thigh|leg|wing|fillet|drumstick")

# Too little to count, or nearly nothing in it: forgotten without a word when not weighed.
_TRIFLE = set(
    "eau eau-gazeuse glacon bouillon vinaigre levure levure-chimique bicarbonate vanille gelatine colorant fleur-d-oranger "
    "agar-agar the cafe extrait-d-amande citronnelle citron-confit sauce-piquante sauce-worcestershire persil basilic coriandre "
    "ciboulette menthe aneth estragon cerfeuil romarin thym laurier sauge origan marjolaine sarriette bouquet-garni "
    "herbes-de-provence herbes persillade ail piment gingembre moutarde citron citron-vert".split())

# A tin of chickpeas holds a third of the energy of dry ones.
_COOKED = re.compile(r"(?<![a-z])(?:boites?|conserves?|bocal|bocaux|cuite?s?|egoutt\w+|canned|tinned|cooked|drained|cans?|tins?)(?![a-z])")
_DRY = re.compile(r"(?<![a-z])(?:secs?|seches?|tremp\w+|dried|dry)(?![a-z])")


@cache
def _table() -> dict[str, dict]:
    with (ingredients.DATA / "nutrition.csv").open(encoding="utf-8") as file:
        return {ingredients.slug(r["food"]): {k: float(r[k]) if r[k] else None for k in (*VALUES, "piece")}
                for r in csv.DictReader(file, delimiter=";")}


def _values(food: str, raw: str, unit: str | None) -> dict | None:
    said = names.plain(raw)
    if (unit == "can" or _COOKED.search(said)) and f"{food}-cuit" in _table():
        return _table()[f"{food}-cuit"]
    if _DRY.search(said) and f"{food}-sec" in _table():
        return _table()[f"{food}-sec"]
    found = _table().get(food)
    return found if found and found["kcal"] is not None else None


def grams(line: Mapping) -> float | None:
    """What the line weighs. None when we would have to invent it."""
    food, unit, n = line["food"], line["unit"], line["quantity"]
    if food not in ingredients.foods() or not n:
        return None
    if line["quantity_max"]:
        n = (n + line["quantity_max"]) / 2
    if unit in _G:
        return n * _G[unit]
    if unit in _ML:
        aisle = ingredients.foods()[food].aisle
        return n * _ML[unit] * _DENSITY.get(food, _DENSITY_OF_AISLE.get(aisle, 0.7))
    if unit in (None, "piece"):
        if unit is None and food in _WHOLE and not _CUT.search(names.plain(line["raw"])):
            return n * _WHOLE[food]
        # "3 morceaux de sucre", "2 morceaux de poulet": only cuts of meat and fish are one piece each.
        one = _table()[food]["piece"] if unit is None or ingredients.foods()[food].aisle in ("meat", "fish") else None
    else:
        one = _PORTIONS.get(unit, {}).get(food) or _ANY.get(unit)
    return n * one if one else None


def estimate(lines: Iterable[Mapping], servings: int | None) -> dict | None:
    """For one portion, or the whole recipe when we do not know how many it makes.

    `missing` holds the lines left out. The figures are null when they are too many.
    """
    total, counted, missing = dict.fromkeys(VALUES, 0.0), 0, []
    for line in lines:
        if line["status"] == "heading":
            continue
        food, weight = line["food"], grams(line)
        values = _values(food, line["raw"], line["unit"]) if food else None
        trifle = food in _TRIFLE or food in ingredients.foods() and ingredients.foods()[food].aisle == "spices"
        # A litre of oil is for frying: nobody drinks it.
        frying = food in ("huile", "huile-d-olive") and (weight or 0) > 200
        if weight is None or values is None or frying:
            if not trifle:
                missing.append(line["raw"])
            continue
        counted += not trifle
        for v in VALUES:
            total[v] += (values[v] or 0) * weight / 100
    if not counted and not missing:
        return None
    enough = counted > 0 and len(missing) * 2 <= counted
    return {"servings": servings, "missing": missing,
            **{v: round(total[v] / (servings or 1)) if enough else None for v in VALUES}}
