"""Turns a recipe web page into a draft the user reviews before saving."""

import html
import json
import re
from collections.abc import Callable
from typing import Any

from recipe_scrapers import scrape_html

import ingredients


def _clean(text: Any, limit: int) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(text or "")))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def _plain_steps(steps: list) -> list[str]:
    """Some sites (mangerbouger.fr) publish the data of their text editor instead of text."""
    out = []
    for step in steps:
        if not str(step).startswith('[{"'):
            out.append(step)
            continue
        if out and re.fullmatch(r"Étape \d+", str(out[-1])):
            out.pop()

        def words(node: Any) -> str:
            if isinstance(node, list):
                return "".join(map(words, node))
            return str(node.get("text", "")) + words(node.get("children", [])) + ("\n" if node.get("type") else "")

        try:
            out += words(json.loads(step)).split("\n")
        except (ValueError, AttributeError):
            continue
    return out


def _try(read: Callable[[], Any]) -> Any:
    # Each site breaks in its own way: a missing part must not lose the others.
    try:
        return read()
    except Exception:
        return None


def _minutes(value: Any) -> int | None:
    return int(value) if isinstance(value, (int, float)) and 0 < value <= 100_000 else None


def _picture(url: str) -> str:
    """Empty for the drawing sites show when a recipe has no photo."""
    return "" if re.search(r"/default[^/]*$", url.split("?")[0]) else url


def draft(page: str, url: str) -> dict | None:
    """None when the page holds no recipe we can read."""
    recipe = _try(lambda: scrape_html(page, org_url=url, supported_only=False))
    if recipe is None:
        return None
    lines: list[str] = []
    for group in _try(recipe.ingredient_groups) or []:
        if group.purpose:
            lines.append(_clean(group.purpose, 200).rstrip(" :") + " :")
        lines += [_clean(i, 500) for i in group.ingredients]
    if not lines:
        lines = [_clean(i, 500) for i in _try(recipe.ingredients) or []]
    lines = [part for line in lines if line for part in ingredients.split(line)]
    steps = [_clean(s, 5000) for s in _plain_steps(_try(recipe.instructions_list) or [])]
    # Sites add words for search engines: "Gratin dauphinois : la meilleure recette".
    title = re.sub(r"\s+[:|–-]\s+(?:la |les |nos )?(?:meilleures? )?recettes?\b.*$", "", _clean(_try(recipe.title), 200), flags=re.I)
    if not title or not (lines or steps):
        return None
    servings = re.search(r"\d+", str(_try(recipe.yields) or "")) or (
        re.search(r'(?<="portions":)\d+', page) if "mangerbouger.fr/" in url else None)
    prep, cook = _minutes(_try(recipe.prep_time)), _minutes(_try(recipe.cook_time))
    if prep is None and cook is None:
        prep = _minutes(_try(recipe.total_time))
    return {
        "title": title,
        "servings": int(servings[0]) if servings and 1 <= int(servings[0]) <= 1000 else None,
        "prep_minutes": prep,
        "cook_minutes": cook,
        "ingredients": lines[:200],
        "steps": [s for s in steps if s][:100],
        "source_url": url[:2000],
        "image": _picture(str(_try(recipe.image) or "")),
    }
