"""Tonight? Scores what could be eaten, and says why. No database here.

The weights are fixed and shown to people (GET /tonight/rules): a suggestion nobody can
explain is one nobody trusts.
"""

import hashlib
from collections.abc import Iterable, Mapping
from datetime import date

import diet
import ingredients
import seasons
import shopping

WEIGHTS = {
    "leftover": 5, "expires": 3, "uses_soon": 3, "all_home": 3, "missing": -1,
    "likes": 1.5, "dislikes": -3, "recent": -4, "long_ago": 1, "planned": -4,
    "check": -2, "favourite": 2, "rating": 1.5, "to_try": 1, "cuisine": 2, "near": 2, "price": 0, "new_place": -1.5,
    "in_season": 1, "out_season": -1, "dish_out": 1.5, "waiting": 1,
}
SHOWN = 4

_SWEET = {"sucre", "sucre-roux", "sucre-glace", "sucre-vanille", "miel", "sirop-d-erable", "sirop-d-agave", "chocolat-noir",
          "chocolat-au-lait", "chocolat-blanc", "pepite-de-chocolat", "confiture", "lait-concentre", "creme-de-marrons",
          "pate-a-tartiner", "sucre-de-coco", "caramel"}
_SAVOURY = {"poivre", "ail", "oignon", "oignon-rouge", "oignon-nouveau", "echalote", "moutarde", "bouillon", "sauce-soja",
            "nuoc-mam", "pates", "nouilles", "parmesan", "gruyere", "emmental", "fromage-rape", "feta", "mozzarella", "tofu"}
# Tags people write. They win over the guess.
_NOT_A_MEAL = {"dessert", "desserts", "gâteau", "gâteaux", "goûter", "petit-déjeuner", "petit déjeuner", "boisson", "boissons",
               "cocktail", "sauce", "sauces", "apéritif", "apéro", "confiture", "biscuit", "biscuits", "cake", "breakfast", "drink", "snack"}
_MEAL = {"plat", "plat principal", "plats", "repas", "main", "main course", "dinner", "dîner", "déjeuner", "lunch"}


def is_meal(tags: Iterable[str], foods: Iterable[str]) -> bool:
    """Nobody wants a cake suggested for dinner."""
    tags, foods = set(tags), set(foods)
    if tags & _MEAL:
        return True
    if tags & _NOT_A_MEAL:
        return False
    savoury = foods & _SAVOURY or any(ingredients.foods()[f].aisle in ("meat", "fish") for f in foods if f in ingredients.foods())
    return bool(savoury or not foods & _SWEET)


class Option:
    """Something to eat, with the reasons that move it up or down."""

    def __init__(self, key: str, kind: str, title: str, **facts):
        self.key, self.kind, self.title, self.facts = key, kind, title, facts
        self.reasons: list[dict] = []
        self.warnings: list[dict] = []
        self.score = 0.0

    @property
    def home(self) -> bool:
        return self.kind in ("recipe", "leftover")

    def why(self, code: str, times: float = 1, **details) -> None:
        self.score += WEIGHTS.get(code, 0) * times
        self.reasons.append({"code": code, **details})

    def out(self) -> dict:
        return {"key": self.key, "kind": self.kind, "home": self.home, "title": self.title, **self.facts,
                "reasons": self.reasons, "warnings": self.warnings}


def tastes(option: Option, foods: set[str], people: list[Mapping]) -> None:
    likes = {f: p["name"] for p in people for f in p["likes"] if f in foods}
    if likes:
        option.why("likes", min(len(likes), 2), foods=sorted(likes), people=sorted(set(likes.values())))
    for p in people:
        if bad := [f for f in p["dislikes"] if f in foods]:
            option.why("dislikes", min(len(bad), 2), foods=bad, people=[p["name"]])


def allergies(option: Option, meal: diet.Dish | None, people: list[Mapping]) -> bool:
    """False when someone cannot eat it. A doubt is shown, never hidden."""
    for p in people:
        if not diet.needs(p):
            continue
        # Leftovers of something without a recipe: we know nothing.
        found = diet.check(meal or diet.Dish(), p)
        if found["status"] == "contains":
            return False
        if found["status"] == "check":
            option.warnings.append({"person": p["name"], **found})
    if option.warnings:
        option.score += WEIGHTS["check"]
    return True


def last_time(option: Option, last: date | None, today: date) -> None:
    if last is None:
        return
    days = (today - last).days
    if days <= 10:
        option.why("recent", 1 if days <= 5 else 0.5, date=last)
    elif days >= 45:
        option.why("long_ago", date=last)


def stock_use(option: Option, foods: set[str], at_home: set[str], soon: set[str]) -> None:
    """`at_home` empty means the household does not follow its stock: nothing to say."""
    if used := foods & soon:
        option.why("uses_soon", min(len(used), 2), foods=sorted(used))
    if not at_home:
        return
    missing = foods - at_home - shopping.STAPLES - shopping.NOT_BOUGHT
    if missing:
        option.why("missing", min(len(missing), 6), n=len(missing), foods=sorted(missing)[:3])
    elif foods:
        option.why("all_home")


def season(option: Option, meal: diet.Dish, month: int) -> None:
    good, bad = seasons.judge({f: raws for f, raws in meal.lines.items() if f in meal.foods}, month)
    if good:
        option.why("in_season", min(len(good), 2), foods=sorted(good))
    if bad:
        option.why("out_season", min(len(bad), 2), foods=sorted(bad))


def _daily(key: str, day: date) -> float:
    """Shuffles equals, differently each day, but not at each look."""
    return hashlib.sha256(f"{day}{key}".encode()).digest()[0] / 255


def choose(options: list[Option], day: date, shown: int = SHOWN) -> list[Option]:
    """The best ones, with home and outside both present whenever both exist."""
    ranked = sorted(options, key=lambda o: (-(o.score + _daily(o.key, day)), o.key))
    half = shown // 2
    home, out = [o for o in ranked if o.home], [o for o in ranked if not o.home]
    n_home = max(min(len(home), half), min(len(home), shown - len(out)))
    kept = home[:n_home] + out[:shown - n_home]
    return sorted(kept, key=ranked.index)
