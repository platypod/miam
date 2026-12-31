"""Recipes to discover: our own copy of what a few publishers offer, refreshed every month.

Only sources whose terms allow it, read slowly and with our name (see README, "Outside services"):
  wikibooks     the "Livre de cuisine" of French Wikibooks, CC BY-SA, through its API
  metro         "Recettes de chefs" by METRO France, Licence Ouverte, one file on data.gouv.fr
  mangerbouger  Santé publique France, non-commercial use with credit: we keep the title, the
                ingredients and the link. The steps are read on the site when someone keeps the recipe
"""

import asyncio
import html
import json
import logging
import re
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from urllib.parse import quote, urlencode
from uuid import NAMESPACE_URL, UUID, uuid5

import asyncpg

import db
import diet
import importer
import ingredients
import names
import suggest
from config import settings
from fetch import FetchError, fetch_page

log = logging.getLogger("miam.recipes")
EVERY = timedelta(days=30)
AGAIN = timedelta(days=180)  # one page on a site changes rarely


@dataclass
class Found:
    ref: str
    title: str
    url: str
    lines: list[str]
    steps: list[str] = field(default_factory=list)
    servings: int | None = None
    prep_minutes: int | None = None
    cook_minutes: int | None = None
    tags: list[str] = field(default_factory=list)


def _servings(text: str) -> int | None:
    m = re.search(r"(?:pour|p\.)\s*(?:environ\s*)?(\d{1,3})(?:\s*(?:à|-|ou)\s*\d{1,3})?\s*(?:personne|pers\b|convive|portion|part)", text, re.I)
    return int(m[1]) if m and 1 <= int(m[1]) <= 100 else None


def _minutes(text: str, what: str) -> int | None:
    """"Temps de préparation : 1 h 30"."""
    m = re.search(rf"(?:temps|durée)\s+(?:de |d')?(?:la )?{what}[^\d\n]{{0,15}}(?:(\d+)\s*(?:h|heures?)\b)?\s*(?:(\d+)\s*(?:à \d+\s*)?(?:mn|min\w*)?)?", text, re.I)
    total = int(m[1] or 0) * 60 + int(m[2] or 0) if m else 0
    return total if 0 < total <= 3000 else None


# --------------------------------------------------------------- Wikibooks

WIKI = "https://fr.wikibooks.org"
_PREFIX = "Livre de cuisine/"
# Its categories, and the tag they give. The first ones say that it is no meal.
_WIKI_TAGS = [
    (r"cocktail|boisson|vodka|rhum|apéritif", "boisson"), (r"dessert|pâtisserie|gâteau|sucrée|confiserie|glace|biscuit|confiture", "dessert"),
    (r"^sauces?", "sauce"), (r"^pains?\b", "pain"), (r"accompagnement", "accompagnement"), (r"entrée|tapas", "entrée"),
    (r"plat principal|poisson|viande|pizza|pâtes alimentaires|à base de riz|fondue", "plat"), (r"soupe", "soupe"), (r"salade", "salade"),
    (r"végétarien", "végétarien"), (r"végétalien", "végan"),
]


def _wiki_text(text: str) -> str:
    """Wiki markup to plain text. A template we do not know disappears."""
    text = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>|<gallery.*?</gallery>|\{\|.*?\|\}", "", text, flags=re.S)
    text = re.sub(r"\[\[\s*Catégorie\s*:[^\]]*\]\]", "", text, flags=re.I)
    text = re.sub(r"\[\[(?:Fichier|File|Image)\s*:(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", text, flags=re.I)

    def template(m: re.Match) -> str:
        name, *parts = (p.strip() for p in m[1].split("|"))
        parts = [p for p in parts if not re.match(r"[\w'’-]*\s*=", p)]
        name = name.lower()
        if name in ("i", "i'", "i’", "ingrédient", "ustensile", "u") and parts:
            return parts[-1]
        if name in ("unité", "unite", "nb", "nobr", "formatnum", "température", "tmp") and parts:
            return " ".join(parts[:2])
        if name in ("fraction", "frac") and len(parts) > 1:
            return "/".join(parts[-2:])
        return ""

    for _ in range(3):  # one inside another
        text = re.sub(r"\{\{([^{}]*)\}\}", template, text)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]|]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", text)
    text = re.sub(r"'{2,}|<[^>]+>|__[A-Z]+__", "", text)
    return html.unescape(text).replace("\u00a0", " ")


def _items(body: str, prose: bool = False) -> list[str]:
    """Bullets and numbered lines. A title inside becomes "Title :"."""
    out = []
    for line in body.split("\n"):
        line = line.strip()
        if title := re.match(r"(={2,6})\s*(.+?)\s*\1", line):
            out.append(title[2].rstrip(" :") + " :")
        elif re.match(r"[*#:;]+", line) and (words := line.lstrip("*#:; ").strip()):
            out.append(words)
        elif prose and len(line) > 15:
            out.append(line)
    return [re.sub(r"\s+", " ", x) for x in out]


def read_wiki(name: str, source: str) -> Found | None:
    title = name.removeprefix(_PREFIX).split("/")[-1]
    title = re.sub(r"\s*\(?\d+\)?$", "", title).strip()
    if re.match(r"(?:Recettes?|Cuisines?|Liste)\b", title):  # a page about recipes
        return None
    categories = [c.strip() for c in re.findall(r"\[\[\s*Catégorie\s*:\s*([^\]|]*)", source, re.I)]
    text = _wiki_text(source)
    parts = re.split(r"^(={2,6})[ \t]*(.+?)[ \t]*\1[ \t]*$", text, flags=re.M)
    # parts: what comes first, then (marks, title, body) for each section.
    sections = [(len(parts[n]), parts[n + 1], parts[n + 2]) for n in range(1, len(parts) - 2, 3)]

    def whole(start: int) -> str:
        """A section with those inside it."""
        level, _, body = sections[start]
        for deeper, heading, more in sections[start + 1:]:
            if deeper <= level:
                break
            body += f"\n{'=' * deeper}{heading}{'=' * deeper}\n{more}"
        return body

    def first(pattern: str) -> int | None:
        return next((n for n, s in enumerate(sections) if re.search(pattern, s[1], re.I)), None)

    # Several lists on a page are several recipes: which steps go with which is anyone's guess.
    where = [n for n, s in enumerate(sections) if re.search(r"ingr[ée]dient", s[1], re.I)]
    how = first(r"pr[ée]paration|recette|r[ée]alisation|confection|[ée]tapes|instructions|marche à suivre")
    if len(where) != 1 or how is None or how == where[0]:
        return None
    body = whole(where[0])
    if re.search(r"^={2,6}.*(?:pr[ée]paration|r[ée]alisation)", body, re.I | re.M):
        body = sections[where[0]][2]
    lines = [x.rstrip(" ,;.") for x in _items(body)]
    lines = [x for x in lines if x and len(x) <= 200 and not re.match(r"pour \d+ personnes?\b", x, re.I)]
    steps = _items(whole(how), prose=True)
    if not title or len([x for x in lines if not x.endswith(":")]) < 2 or not steps:
        return None
    tags = [tag for pattern, tag in _WIKI_TAGS if any(re.search(pattern, c, re.I) for c in categories)]
    tags += [m[1].lower() for c in categories if (m := re.fullmatch(r"Cuisine ([\w-]+)", c))]
    if name.startswith(_PREFIX + "Boissons/"):
        tags = ["boisson"]
    elif "plat" not in tags and re.match(r"(?:pâtes? (?:à|brisée|feuilletée|sablée)|sauce|sirop|gâteaux? |confitures?|crème (?!de)|pain )", title, re.I):
        tags.append("dessert" if re.match("gâteau|crème", title, re.I) else "sauce" if title.lower().startswith("sauce") else "accompagnement")
    return Found(name, title[0].upper() + title[1:], f"{WIKI}/wiki/{quote(name.replace(' ', '_'))}", lines, steps,
                 _servings(f"{sections[where[0]][1]}\n{body}") or _servings(text),
                 _minutes(text, "préparation"), _minutes(text, "cuisson"), tags)


async def wikibooks(_: Callable[[str], bool]) -> AsyncIterator[Found | str]:
    onward: dict = {}
    while True:
        query = {"action": "query", "generator": "allpages", "gapprefix": _PREFIX, "gaplimit": 50, "gapfilterredir": "nonredirects",
                 "prop": "revisions", "rvprop": "content", "rvslots": "main", "format": "json", "formatversion": 2, "maxlag": 5, **onward}
        data = json.loads((await fetch_page(f"{WIKI}/w/api.php?{urlencode(query)}"))[0])
        if "error" in data:
            raise FetchError(str(data["error"].get("code")))
        for page in data.get("query", {}).get("pages", ()):
            if page.get("revisions") and (found := read_wiki(page["title"], page["revisions"][0]["slots"]["main"]["content"])):
                yield found
        onward = data.get("continue")
        if not onward:
            return
        await asyncio.sleep(1)


# ------------------------------------------------------------------- METRO

METRO = "https://www.data.gouv.fr/api/1/datasets/r/ab49172a-a234-43ac-accd-a4f89736dcc5"
_METRO_TAGS = {"desserts": "dessert", "sauces": "sauce", "planches apéritives": "apéritif", "réceptions": "apéritif", "cocktails": "boisson"}


def read_metro(data: list[dict]) -> list[Found]:
    out = []
    for r in data:
        category = r["category"]["fr"].lower()
        lines, steps, last = [], [], None
        for i in r["ingredients"]:
            if i.get("section") and i["section"] != last:
                last = i["section"]
                lines.append(last.capitalize().rstrip(" :") + " :")
            raw = re.sub(r"^(?:pm|qs|q\.s\.?)\s+", "", i["raw"].strip(), flags=re.I)
            raw = re.sub(r"^(\d+(?:[.,]\d+)?)(?=[A-Za-zÀ-ÿ])", r"\1 ", raw)
            lines.append(re.sub(r"^([\d.,]+ ?[a-z]*) [–-] ", r"\1 ", raw))
        last = None
        for s in r["steps"]:
            if s.get("section") and s["section"] != last:
                last = s["section"]
                steps.append(last.capitalize().rstrip(" :") + " :")
            steps.append(s["text"].strip())
        minutes = r["duration"].get("minutes") if r.get("duration") else None
        out.append(Found(r["recipe_id"], r["title"].strip(), r["url"], [x for x in lines if x.strip()], [x for x in steps if x],
                         r["servings"], minutes, None, [_METRO_TAGS.get(category, "plat")]))
    return out


async def metro(_: Callable[[str], bool]) -> AsyncIterator[Found | str]:
    for found in read_metro(json.loads((await fetch_page(METRO))[0])):
        yield found


# ------------------------------------------------------------ Manger Bouger

MANGERBOUGER = "https://www.mangerbouger.fr/manger-mieux/la-fabrique-a-menus/recettes"
PAUSE = 5
_MB_TAGS = {"DESSERT": "dessert", "FULL_COURSE": "plat", "MAIN_COURSE": "plat", "DISH": "plat", "STARTER": "entrée", "SIDE_DISH": "accompagnement",
            "SIDE": "accompagnement", "SNACK": "goûter", "BREAKFAST": "petit-déjeuner", "DRINK": "boisson", "SAUCE": "sauce"}


def read_mangerbouger(ref: str, page: str) -> Found | None:
    draft = importer.draft(page, f"{MANGERBOUGER}/{ref}")
    if not draft or len(draft["ingredients"]) < 2:
        return None
    category = re.search(r'"recipeCategory"\s*:\s*"(\w+)"', page)
    tag = _MB_TAGS.get(category[1]) if category else None
    return Found(ref, draft["title"], f"{MANGERBOUGER}/{ref}", draft["ingredients"], [], draft["servings"],
                 draft["prep_minutes"], draft["cook_minutes"], [tag] if tag else [])


async def mangerbouger(known: Callable[[str], bool]) -> AsyncIterator[Found | str]:
    """Yields a bare reference for a recipe that is still there and was read not long ago."""
    seen: set[str] = set()
    empty = 0
    for number in range(1, 400):
        listing, _ = await fetch_page(f"{MANGERBOUGER}?page={number}")
        refs = [r for r in dict.fromkeys(re.findall(r"la-fabrique-a-menus/recettes/(\d+-[a-z0-9-]*)", listing)) if r not in seen]
        # The last pages still show a few recipes, always the same.
        empty = 0 if refs else empty + 1
        if empty == 2:
            return
        for ref in refs:
            seen.add(ref)
            if known(ref):
                yield ref
                continue
            await asyncio.sleep(PAUSE)
            try:
                found = read_mangerbouger(ref, (await fetch_page(f"{MANGERBOUGER}/{ref}"))[0])
            except FetchError:
                continue
            if found:
                yield found
        await asyncio.sleep(PAUSE)


# ----------------------------------------------------------------- keeping

SOURCES = {"wikibooks": wikibooks, "metro": metro, "mangerbouger": mangerbouger}


def row(source: str, found: Found) -> tuple:
    lines = [part[:500] for line in found.lines for part in ingredients.split(line) if part][:200]
    foods = sorted({line.food for line in map(ingredients.read, lines) if line.food and line.status != "heading"})
    known = ingredients.foods()
    words = " ".join([found.title, *found.tags, *(f"{known[f].fr} {known[f].en}" for f in foods)])
    return (uuid5(NAMESPACE_URL, f"{source}:{found.ref}"), source, found.ref, found.title[:200], names.plain(words), found.url, found.servings,
            found.prep_minutes, found.cook_minutes, bool(foods) and ("plat" in found.tags or not {"accompagnement", "pain", "entrée"} & set(found.tags)) and suggest.is_meal(found.tags, foods),
            found.tags, lines, [s[:5000] for s in found.steps][:100], foods)


SAVE = """
    INSERT INTO public_recipe (id, source, ref, title, search, url, servings, prep_minutes, cook_minutes, meal, tags, lines, steps, foods)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
    ON CONFLICT (id) DO UPDATE SET title = excluded.title, search = excluded.search, url = excluded.url, servings = excluded.servings,
        prep_minutes = excluded.prep_minutes, cook_minutes = excluded.cook_minutes, meal = excluded.meal, tags = excluded.tags,
        lines = excluded.lines, steps = excluded.steps, foods = excluded.foods, read_at = now()
"""


async def refresh(source: str) -> int:
    async with db.system_tx() as conn:
        rows = await conn.fetch("SELECT ref, read_at > now() - $2::interval AS recent FROM public_recipe WHERE source = $1", source, AGAIN)
    recent = {r["ref"] for r in rows if r["recent"]}
    there: list[str] = []
    # One at a time: a long reading that is cut short goes on from where it was.
    async for found in SOURCES[source](recent.__contains__):
        there.append(found if isinstance(found, str) else found.ref)
        if isinstance(found, Found):
            async with db.system_tx() as conn:
                await conn.execute(SAVE, *row(source, found))
    if not there or len(there) < len(rows) / 2:
        raise ValueError(f"only {len(there)} recipes from {source}, had {len(rows)}: keeping them")
    async with db.system_tx() as conn:
        await conn.execute("DELETE FROM public_recipe WHERE source = $1 AND ref <> ALL($2::text[])", source, there)
        await conn.execute(
            "INSERT INTO reference_state (name, refreshed_at, rows) VALUES ($1, now(), $2) "
            "ON CONFLICT (name) DO UPDATE SET refreshed_at = now(), rows = excluded.rows", f"recipes:{source}", len(there))
    return len(there)


async def _keep(source: str) -> None:
    while True:
        wait = 6 * 3600
        try:
            async with db.system_tx() as conn:
                due = await conn.fetchval("SELECT coalesce(max(refreshed_at) < now() - $1::interval, true) "
                                          "FROM reference_state WHERE name = $2", EVERY, f"recipes:{source}")
            if due:
                log.info("Reading recipes from %s", source)
                log.info("%d recipes from %s", await refresh(source), source)
        except (FetchError, asyncpg.PostgresError, OSError, ValueError, KeyError, TypeError) as e:
            log.warning("Recipes from %s not refreshed, will try again: %s", source, e)
        await asyncio.sleep(wait)


async def keep_fresh() -> None:
    """Runs for as long as the app does."""
    async with asyncio.TaskGroup() as group:
        for source in settings.recipe_sources:
            if source in SOURCES:
                group.create_task(_keep(source))
            else:
                log.warning("Unknown recipe source: %s", source)


FIELDS = "id, source, title, url, servings, prep_minutes, cook_minutes, tags, foods"


async def get(conn: asyncpg.Connection, recipe_id: UUID) -> asyncpg.Record | None:
    return await conn.fetchrow(f"SELECT {FIELDS}, lines, steps FROM public_recipe WHERE id = $1", recipe_id)


@dataclass(frozen=True)
class Known:
    """A recipe with what is worked out from its ingredients: too long to do again at each look."""
    facts: dict
    dish: diet.Dish
    search: str
    meal: bool
    size: int  # ingredients


_known: tuple[object, list[Known]] = (None, [])


async def everything(conn: asyncpg.Connection) -> list[Known]:
    """All of them, kept in memory until they change."""
    global _known
    stamp = tuple(await conn.fetchrow("SELECT count(*), max(read_at) FROM public_recipe"))
    if _known[0] != stamp:
        rows = await conn.fetch(f"SELECT {FIELDS}, lines, search, meal FROM public_recipe ORDER BY title, id")
        # Some sources hold the same recipe twice.
        once = {(names.plain(r["title"]), frozenset(r["foods"])): r for r in reversed(rows)}
        _known = (stamp, await asyncio.to_thread(lambda: [_work_out(r) for r in reversed(once.values())]))
    return _known[1]


def read_lines(lines: list[str]) -> list[dict]:
    return [{"raw": line.raw, "status": line.status, "food": line.food} for line in map(ingredients.read, lines)]


def _work_out(r: asyncpg.Record) -> Known:
    lines = read_lines(r["lines"])
    return Known({k: r[k] for k in ("id", "source", "title", "url", "servings", "prep_minutes", "cook_minutes", "tags")},
                 diet.dish(lines, r["title"]), r["search"], r["meal"], sum(line["status"] != "heading" for line in lines))
