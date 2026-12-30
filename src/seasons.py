"""What grows in France, month by month. No database here.

The months come from ADEME's Impact CO2 (see src/data/README.md). Foods that keep all year,
come from far away or are mostly bought dried or canned are left out: nothing to say.
"""

import csv
import re
from collections.abc import Mapping
from functools import cache

import ingredients
import names

# A tin of tomatoes has no season.
_KEPT = re.compile(r"(?<![a-z])(?:surgel\w+|congel\w+|boites?|conserves?|bocal|bocaux|sech\w+|secs?|sirop|frozen|canned|tinned|dried|jus|compote)(?![a-z])")


@cache
def months() -> dict[str, frozenset[int]]:
    with (ingredients.DATA / "seasons.csv").open(encoding="utf-8") as file:
        return {ingredients.slug(r["food"]): frozenset(map(int, r["months"].split()))
                for r in csv.DictReader(file, delimiter=";")}


def fresh(lines: Mapping[str, list[str]]) -> set[str]:
    """Of the foods read, with their lines as written: those that have a season and are bought fresh."""
    return {f for f, raws in lines.items() if f in months() and not all(_KEPT.search(names.plain(r)) for r in raws)}


def judge(lines: Mapping[str, list[str]], month: int) -> tuple[set[str], set[str]]:
    """Those in season, and those out of it."""
    seasonal = fresh(lines)
    good = {f for f in seasonal if month in months()[f]}
    return good, seasonal - good
