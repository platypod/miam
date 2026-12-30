"""Allergies and diets: what a recipe's ingredients say about a person. No database here.

A wrong "safe" is dangerous, so there are three answers and none of them is "safe":
  contains   an ingredient holds it
  check      it may hold it, or we could not read everything
  not_found  nothing in the ingredients as written
"""

import csv
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import cache

import ingredients
import names

# The 14 of EU regulation 1169/2011.
ALLERGENS = ("gluten", "crustaceans", "eggs", "fish", "peanuts", "soy", "milk", "nuts", "celery", "mustard",
             "sesame", "sulphites", "lupin", "molluscs")
_FLESH = {"meat", "pork", "fish", "crustaceans", "molluscs"}
DIETS = {
    "vegetarian": _FLESH,
    "vegan": _FLESH | {"eggs", "milk", "animal"},
    "pescatarian": {"meat", "pork"},
    "no_pork": {"pork"},
    "no_alcohol": {"alcohol"},
}
# "mixed": a ready-made food whose ingredients we cannot know.
MIXED = "mixed"
CODES = {*ALLERGENS, "meat", "pork", "animal", "alcohol", MIXED}

# Said in the line, but lost when it is read as a food: "huile d'arachide" is an oil.
_SAID = {
    "peanuts": r"arachides?|cacahu\w+|peanuts?|groundnuts?",
    "nuts": r"huile de (?:noix|noisettes?)|(?:lait|creme|boisson) d'amandes?|almonds?|hazelnuts?|walnuts?|cashews?|pralin\w*|frangipane",
    "gluten": r"seitan|epeautre|seigle|orge|wheat|barley|rye",
    "soy": r"soja|soya?",
    "milk": r"au beurre|pur beurre|lactose|lactoserum",
    "sesame": r"sesames?",
    "pork": r"porcs?|pork",
    "fish": r"anchois|anchov\w+|colatura",
    "celery": r"celeris?|celery",
    "mustard": r"moutardes?|mustard",
    "lupin": r"lupins?",
}
_SAID_RE = {code: re.compile(rf"(?<![a-z])(?:{words})(?![a-z])") for code, words in _SAID.items()}
# "sans gluten" says the opposite. Not trusted, but no reason to say "contains".
_WITHOUT = re.compile(r"(?<![a-z])(?:sans|non|free of|without)\s+[a-z']+(?:\s+(?:ni|et|ou|or)\s+[a-z']+)*|[a-z]+-free")
# "une noix de beurre" is an amount, "curry jaune" a colour.
_KNOB = re.compile(r"(?<![a-z])(?:noix|noisettes?) (?:de |d')(?!coco|cajou|pecan|macadamia|muscade|gre)|(?<![a-z])(?:jaune|bleu)s?(?! d)(?![a-z])")


@cache
def _contents() -> dict[str, tuple[frozenset[str], frozenset[str]]]:
    with (ingredients.DATA / "contents.csv").open(encoding="utf-8") as file:
        return {ingredients.slug(r["food"]): (frozenset(r["contains"].split()), frozenset(r["may"].split()))
                for r in csv.DictReader(file, delimiter=";")}


def contents(food: str) -> tuple[frozenset[str], frozenset[str]]:
    """What a food contains, and what it may contain. One we do not know may contain anything."""
    return _contents().get(food) or (frozenset(), frozenset(CODES))


@dataclass
class Dish:
    """A recipe's lines, summed up once and compared with each person."""
    foods: set[str] = field(default_factory=set)
    contains: dict[str, list[str]] = field(default_factory=dict)  # code: the lines it comes from
    may: dict[str, list[str]] = field(default_factory=dict)
    lines: dict[str, list[str]] = field(default_factory=dict)  # food, read or only named: its lines
    unread: list[str] = field(default_factory=list)
    empty: bool = True


def dish(lines: Iterable[Mapping], title: str = "") -> Dish:
    """`title` counts too: lists forget the obvious ("Gâteau aux noix", without the walnuts)."""
    out = Dish()
    for line in lines:
        if line["status"] == "heading":
            continue
        out.empty = False
        raw, food = line["raw"], line["food"]
        said = _KNOB.sub(" ", _WITHOUT.sub(" ", names.plain(raw)))
        named = ingredients.mentioned(said) - {food}
        contains, may = set(), set()
        if food in ingredients.foods():
            out.foods.add(food)
            contains, may = (set(codes) for codes in contents(food))
        else:  # even when a person said the line is right as it is: nothing we can compare
            out.unread.append(raw)
        contains |= {code for code, pattern in _SAID_RE.items() if pattern.search(said)}
        for other in named:
            may |= contents(other)[0]
        for code in contains:
            out.contains.setdefault(code, []).append(raw)
        for code in may - contains:
            out.may.setdefault(code, []).append(raw)
        for f in named | ({food} if food else set()):
            out.lines.setdefault(f, []).append(raw)
    if out.empty or ingredients.substitute(title):
        return out
    said = _KNOB.sub(" ", _WITHOUT.sub(" ", names.plain(title)))
    named = ingredients.mentioned(said) - set(out.lines)
    codes = {code for code, pattern in _SAID_RE.items() if pattern.search(said)}
    for code in codes.union(*(contents(f)[0] for f in named)) - set(out.contains):
        out.contains[code] = [title]
    for f in named:
        out.lines[f] = [title]
    return out


def _family(food: str) -> set[str]:
    """"tomate" is also in "tomate cerise" and "coulis de tomate"."""
    words = set(food.split("-"))
    return {f for f in ingredients.foods() if f != food and words <= set(f.split("-"))
            and (food, f) != ("pomme", "pomme-de-terre")}


def needs(person: Mapping) -> bool:
    return bool(person["allergens"] or person["allergy_foods"] or person["diets"])


def check(meal: Dish, person: Mapping) -> dict:
    """`contains` and `check` say what, for which reason, because of which lines."""
    contains, doubt = [], []

    def add(kind: str, what: str, sure: list[str], maybe: list[str]) -> None:
        if sure:
            contains.append({"kind": kind, "what": what, "because": list(dict.fromkeys(sure))})
        elif maybe:
            doubt.append({"kind": kind, "what": what, "because": list(dict.fromkeys(maybe))})

    for code in person["allergens"]:
        add("allergen", code, meal.contains.get(code, []), meal.may.get(code, []))
    for food in person["allergy_foods"]:
        near = [raw for f in _family(food) for raw in meal.lines.get(f, [])]
        add("food", food, meal.lines.get(food, []), near + meal.may.get(MIXED, []) + meal.contains.get(MIXED, []))
    for diet in person["diets"]:
        codes = DIETS[diet]
        add("diet", diet, [r for c in codes for r in meal.contains.get(c, [])],
            [r for c in codes for r in meal.may.get(c, [])])
    status = "contains" if contains else "check" if doubt or meal.unread or meal.empty else "not_found"
    return {"status": status, "contains": contains, "check": doubt, "unread": meal.unread, "empty": meal.empty}
