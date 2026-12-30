"""From recipe lines to things to buy: scaling, merging, adding up. No database here."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

import ingredients

TIMES = "x"  # a line we could not read is bought as written, so many times

# Most kitchens have them: proposed unticked. Water is not bought at all.
STAPLES = {"sel", "poivre", "huile-d-olive", "huile"}
NOT_BOUGHT = {"eau"}

_BASE = {"mg": ("g", 0.001), "g": ("g", 1), "kg": ("g", 1000),
         "ml": ("ml", 1), "cl": ("ml", 10), "dl": ("ml", 100), "l": ("ml", 1000)}


@dataclass
class Need:
    key: str
    food: str | None
    name: str
    aisle: str
    parts: list[tuple[object, float | None, str | None]] = field(default_factory=list)  # entry, quantity, unit

    @property
    def staple(self) -> bool:
        return self.food in STAPLES


def collect(meals: Iterable[tuple[object, float, Iterable[Mapping]]]) -> list[Need]:
    """`meals` gives, for each planned recipe: its entry, its scale, its ingredient lines."""
    needs: dict[str, Need] = {}
    for entry, factor, lines in meals:
        for line in lines:
            if line["status"] == "heading" or line["food"] in NOT_BOUGHT:
                continue
            if line["food"] in ingredients.foods():
                food = ingredients.foods()[line["food"]]
                need = needs.setdefault(food.id, Need(food.id, food.id, "", food.aisle))
                # "2 à 3 oignons": better one too many than one short.
                quantity = line["quantity_max"] or line["quantity"]
                need.parts.append((entry, quantity * factor if quantity else None, line["unit"] if quantity else None))
            else:
                key = "=" + line["raw"].lower()
                need = needs.setdefault(key, Need(key, None, line["raw"], "other"))
                need.parts.append((entry, factor, TIMES))
    return list(needs.values())


def _sums(parts: Iterable[tuple[float | None, str | None]]) -> dict[str | None, float]:
    sums: dict[str | None, float] = {}
    for quantity, unit in parts:
        if quantity is not None:
            base, scale = _BASE.get(unit, (unit, 1))
            sums[base] = sums.get(base, 0) + quantity * scale
    return sums


def enough(stock: list[tuple[float | None, str | None]], needed: Iterable[tuple[float | None, str | None]]) -> bool:
    """Is there enough at home? Something uncounted is: people know better than we do."""
    if not stock or any(quantity is None for quantity, _ in stock):
        return bool(stock)
    here = _sums(stock)
    return all(here.get(unit, 0) >= quantity * 0.99 for unit, quantity in _sums(needed).items())


def total(parts: Iterable[tuple[float | None, str | None]]) -> list[dict]:
    """Add up what can be: weights together, volumes together, the rest unit by unit.

    Nothing is converted between kinds. "200 g" and "2 pots" stay side by side: a guess
    here would make people buy the wrong amount.
    """
    out = []
    for unit, quantity in _sums(parts).items():
        if unit == TIMES and abs(quantity - 1) < 0.01:
            continue
        if unit == "g" and quantity >= 1000:
            quantity, unit = quantity / 1000, "kg"
        elif unit == "ml" and quantity >= 1000:
            quantity, unit = quantity / 1000, "l"
        elif unit == "ml" and quantity >= 10:
            quantity, unit = quantity / 10, "cl"
        out.append({"quantity": round(quantity, 3), "unit": unit})
    return out
