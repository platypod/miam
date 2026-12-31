"""Recipes to discover, from the public sources: recommended, searched, kept."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

import diet
import public_recipes
import suggest
from api.deps import CurrentHousehold, Household, error
from api.people import Foods, people
from api.recipes import RecipeBody, add_recipe, own_photo, read_page

router = APIRouter(prefix="/api/h/{household_id}/public-recipes")
PAGE = 20
CREDIT = {"wikibooks": "Source : Livre de cuisine de Wikibooks, licence CC BY-SA 4.0.", "metro": "Source : METRO France, Licence Ouverte 2.0.",
          "mangerbouger": "Source : mangerbouger.fr. Droits réservés Santé publique France."}
KINDS = {"dessert": {"dessert"}, "starter": {"entrée", "soupe", "salade", "apéritif"}}


class SearchBody(BaseModel):
    """In a body: what people look for says things about them."""
    words: Annotated[list[Annotated[str, Field(min_length=1, max_length=60)]], Field(max_length=10)] = []
    kind: Literal["meal", "starter", "dessert", "any"] = "meal"
    in_season: bool = False
    max_minutes: Annotated[int, Field(ge=1, le=10_000)] | None = None
    # As in the meal ideas: over the members' tastes, for this search only.
    cuisines: Annotated[list[Annotated[str, Field(min_length=1, max_length=40)]], Field(max_length=50)] = []
    foods: Foods = []
    diet_for_all: Literal[tuple(diet.DIETS)] | None = None
    tastes: bool = True
    diets: bool = True
    skip: Annotated[int, Field(ge=0, le=10_000)] = 0


async def _kept(conn: asyncpg.Connection, household: Household) -> dict[str, UUID]:
    return {r["source_url"]: r["id"] for r in await conn.fetch(
        "SELECT source_url, id FROM recipe WHERE household_id = $1 AND source_url IS NOT NULL", household.id)}


@router.post("")
async def search(body: SearchBody, household: CurrentHousehold):
    """The most fitting first: tastes and allergies of the members, season, food to finish."""
    today = date.today()
    async with household.tx() as conn:
        recipes = await public_recipes.everything(conn)
        members = [p for p in await people(conn, household) if not p["guest"]]
        stock = await conn.fetch(
            "SELECT food, place, expires_on FROM stock_item WHERE household_id = $1 AND NOT leftover AND food IS NOT NULL "
            "AND (expires_on IS NULL OR expires_on >= current_date)", household.id)
        kept = await _kept(conn, household)
    members = suggest.this_time(members, body.tastes, body.diets, body.diet_for_all)
    wanted, cuisines = set(body.foods), set(body.cuisines)
    at_home = {s["food"] for s in stock}
    soon = {s["food"] for s in stock if s["place"] != "freezer" and s["expires_on"] and (s["expires_on"] - today).days <= 2}
    words = [w for word in body.words for w in suggest.search_words(word)]
    found, removed = [], 0
    for r in recipes:
        if any(w not in r.search for w in words):
            continue
        if body.kind == "meal" and not r.meal or body.kind in KINDS and not KINDS[body.kind] & set(r.facts["tags"]):
            continue
        if (wanted and not wanted & r.dish.foods) or (cuisines and not suggest.of_cuisine(cuisines, r.facts["title"], r.facts["tags"])):
            continue
        minutes = (r.facts["prep_minutes"] or 0) + (r.facts["cook_minutes"] or 0) or None
        if body.max_minutes and not (minutes and minutes <= body.max_minutes):
            continue
        o = suggest.Option(f"public:{r.facts['id']}", "public", r.facts["title"])
        suggest.season(o, r.dish, today.month)
        if body.in_season and not ({"in_season"} == {x["code"] for x in o.reasons}):
            continue
        if not suggest.allergies(o, r.dish, members):
            removed += 1
            continue
        suggest.stock_use(o, r.dish.foods, at_home, soon)
        suggest.tastes(o, r.dish.foods, members)
        found.append((o, r))
    found.sort(key=lambda x: -(x[0].score + suggest.simple(x[1].size) + 2 * suggest.daily(x[0].key, today)))
    return {
        "recipes": [{**r.facts, "reasons": o.reasons, "warnings": o.warnings, "kept": kept.get(r.facts["url"])}
                    for o, r in found[body.skip:body.skip + PAGE]],
        "count": len(found), "removed": removed, "empty": not recipes,
    }


@router.get("/{public_id}")
async def get_public(public_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        r = await public_recipes.get(conn, public_id)
        if not r:
            raise error(404, "not_found")
        everyone = await people(conn, household)
        kept = await _kept(conn, household)
    meal = diet.dish(public_recipes.read_lines(r["lines"]), r["title"])
    return {**dict(r), "kept": kept.get(r["url"]),
            "verdicts": [{"person": p["name"], **diet.check(meal, p)} for p in everyone if diet.needs(p)]}


@router.post("/{public_id}/keep")
async def keep_public(public_id: UUID, household: CurrentHousehold):
    """Our own copy, to change at will. Asked twice, it is the same one."""
    async with household.tx() as conn:
        r = await public_recipes.get(conn, public_id)
        if not r:
            raise error(404, "not_found")
        if known := (await _kept(conn, household)).get(r["url"]):
            return {"id": known}
    steps, photo = r["steps"], None
    if not steps:
        try:
            draft = await read_page(r["url"], household)
            steps, photo = draft["steps"], draft["photo_id"]
        except HTTPException as e:
            if e.status_code == 429:
                raise
            # The site does not answer: the ingredients and the link are worth keeping.
    body = RecipeBody(title=r["title"], notes=CREDIT.get(r["source"], ""), source_url=r["url"], servings=r["servings"], prep_minutes=r["prep_minutes"], cook_minutes=r["cook_minutes"],
                      tags=r["tags"], ingredients=r["lines"], steps=[s for s in steps if s.strip()], photo_id=photo)
    async with own_photo(), household.tx() as conn:
        # Two taps, or two phones: one copy.
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", f"{household.id}{public_id}")
        known = (await _kept(conn, household)).get(r["url"])
        return {"id": known or await add_recipe(conn, household, body)}
