"""Tonight? A few things to eat, at home or outside, each with its reasons."""

from datetime import date, timedelta
from math import asin, cos, radians, sin, sqrt
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, Field, model_validator

import closures
import diet
import hours
import osm
import suggest
from api.deps import CurrentHousehold, error
from api.people import people
from api.places import Latitude, Longitude, Money
from suggest import Option

router = APIRouter(prefix="/api/h/{household_id}/tonight")


class TonightBody(BaseModel):
    """In a body rather than an address: it says where people are."""
    people: Annotated[list[UUID], Field(max_length=50)] = []
    at: AwareDatetime  # when they will eat, in their own time zone
    where: Literal["any", "home", "out"] = "any"
    max_minutes: Annotated[int, Field(ge=1, le=10_000)] | None = None
    lat: Latitude | None = None
    lon: Longitude | None = None
    max_distance: Annotated[int, Field(ge=100, le=100_000)] = 5000
    budget: Money | None = None  # each
    seen: Annotated[list[Annotated[str, Field(max_length=80)]], Field(max_length=500)] = []

    @model_validator(mode="after")
    def whole_position(self):
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon go together")
        return self


def _metres(lat: float, lon: float, lat2: float, lon2: float) -> float:
    a = sin(radians(lat2 - lat) / 2) ** 2 + cos(radians(lat)) * cos(radians(lat2)) * sin(radians(lon2 - lon) / 2) ** 2
    return 12_742_000 * asin(sqrt(min(1, a)))


@router.get("/rules")
async def rules(_: CurrentHousehold):
    return suggest.WEIGHTS


@router.post("")
async def tonight(body: TonightBody, household: CurrentHousehold):
    day: date = body.at.date()
    async with household.tx() as conn:
        everyone = {p["id"]: p for p in await people(conn, household)}
        # Ignoring someone we do not know would ignore their allergies.
        if any(p not in everyone for p in body.people):
            raise error(404, "not_found")
        eating = [everyone[p] for p in dict.fromkeys(body.people)]
        recipes = await conn.fetch(
            "SELECT id, title, servings, prep_minutes, cook_minutes, tags, photo_id FROM recipe")
        lines: dict[UUID, list] = {}
        for line in await conn.fetch("SELECT recipe_id, raw, status, food FROM ingredient ORDER BY recipe_id, position"):
            lines.setdefault(line["recipe_id"], []).append(line)
        stock = await conn.fetch(
            "SELECT id, name, food, place, expires_on, leftover, recipe_id, portions FROM stock_item "
            "WHERE household_id = $1 AND (expires_on IS NULL OR expires_on >= $2)", household.id, day)
        # Eaten: said so, or planned on a day gone by.
        eaten = {r["what"]: r["day"] for r in await conn.fetch(
            "SELECT coalesce(recipe_id, place_id) AS what, max(day) AS day FROM plan_entry "
            "WHERE household_id = $1 AND (day < $2 OR (day = $2 AND cooked)) GROUP BY 1", household.id, day)}
        planned = {r["what"]: r["day"] for r in await conn.fetch(
            "SELECT coalesce(recipe_id, place_id) AS what, min(day) AS day FROM plan_entry "
            "WHERE household_id = $1 AND NOT cooked AND day BETWEEN $2 AND $3 GROUP BY 1",
            household.id, day, day + timedelta(days=7))}
        places = await conn.fetch(
            "SELECT p.id, p.name, p.lat, p.lon, p.cuisine, p.status, p.favourite, p.rating, o.vegetarian, o.vegan, "
            "  coalesce(nullif(o.opening_hours, ''), p.opening_hours) AS opening_hours, "
            "  (SELECT max(visited_on) FROM visit v WHERE v.place_id = p.id) AS visited_on, "
            "  (SELECT avg(total / cardinality(people))::float8 FROM visit v "
            "   WHERE v.place_id = p.id AND total > 0 AND cardinality(people) > 0) AS price, p.osm_id, "
            f"{hours.CLOSED_PLACE} "
            f"{closures.FIELDS} FROM place p LEFT JOIN osm_place o ON o.id = p.osm_id{closures.JOIN}")
        places = [await closures.tell(conn, p) for p in places]
        eaten_out = {r["recipe_id"]: r["name"] for r in await conn.fetch(
            "SELECT d.recipe_id, p.name FROM dish d JOIN visit v ON v.id = d.visit_id JOIN place p ON p.id = v.place_id "
            "WHERE d.household_id = $1 AND d.recipe_id IS NOT NULL ORDER BY v.visited_on", household.id)}
        around = await conn.fetch(
            f"SELECT {osm.FIELDS}, {hours.CLOSED_OSM}, {osm.DISTANCE} AS distance FROM osm_place o "
            f"WHERE {osm.NEAR} AND {osm.DISTANCE} <= $3 AND o.kind IN ('restaurant', 'fast_food') "
            "AND NOT EXISTS (SELECT 1 FROM place p WHERE p.osm_id = o.id) ORDER BY distance LIMIT 200",
            body.lat, body.lon, float(body.max_distance)) if body.lat is not None and body.where != "home" else []

    options: list[Option] = []
    removed: dict[str, int] = {}

    def drop(reason: str) -> None:
        removed[reason] = removed.get(reason, 0) + 1

    dishes = {r["id"]: diet.dish(lines.get(r["id"], [])) for r in recipes}
    if body.where != "out":
        fresh = [s for s in stock if not s["leftover"] and s["food"]]
        at_home = {s["food"] for s in fresh}
        soon = {s["food"] for s in fresh if s["place"] != "freezer" and s["expires_on"]
                and s["expires_on"] <= day + timedelta(days=2)}
        by_id = {r["id"]: r for r in recipes}
        for s in (s for s in stock if s["leftover"]):
            recipe = by_id.get(s["recipe_id"])
            meal = dishes[recipe["id"]] if recipe else None
            if recipe and not suggest.is_meal(recipe["tags"], meal.foods):
                continue
            o = Option(f"stock:{s['id']}", "leftover", s["name"], stock_id=s["id"], recipe_id=recipe and recipe["id"],
                       portions=s["portions"])
            if not suggest.allergies(o, meal, eating):
                drop("allergy")
                continue
            o.why("leftover", portions=s["portions"], frozen=s["place"] == "freezer")
            if s["place"] != "freezer" and s["expires_on"] and s["expires_on"] <= day + timedelta(days=1):
                o.why("expires", date=s["expires_on"])
            suggest.tastes(o, meal.foods if meal else set(), eating)
            options.append(o)
        for r in recipes:
            meal = dishes[r["id"]]
            if not suggest.is_meal(r["tags"], meal.foods):
                drop("not_a_meal")
                continue
            minutes = (r["prep_minutes"] or 0) + (r["cook_minutes"] or 0) or None
            if body.max_minutes and minutes and minutes > body.max_minutes:
                drop("time")
                continue
            o = Option(f"recipe:{r['id']}", "recipe", r["title"], recipe_id=r["id"], servings=r["servings"],
                       photo_id=r["photo_id"])
            if not suggest.allergies(o, meal, eating):
                drop("allergy")
                continue
            if minutes:
                o.why("minutes", n=minutes)
            elif body.max_minutes:
                o.why("minutes_unknown")
            suggest.stock_use(o, meal.foods, at_home, soon)
            suggest.tastes(o, meal.foods, eating)
            suggest.season(o, meal, day.month)
            suggest.last_time(o, eaten.get(r["id"]), day)
            if r["id"] in eaten_out and r["id"] not in eaten:
                o.why("dish_out", place=eaten_out[r["id"]])
            if r["id"] in planned:
                o.why("planned", date=planned[r["id"]])
            options.append(o)

    diets = {d for p in eating for d in p["diets"]}
    allergic = [p["name"] for p in eating if p["allergens"] or p["allergy_foods"]]
    liked = {c for p in eating for c in p["cuisines"]}

    def outside(o: Option, p, distance: float | None) -> bool:
        """What every place goes through, saved or not."""
        if distance is not None and distance > body.max_distance:
            return drop("far") or False
        if ("vegan" in diets and p["vegan"] is False) or ("vegetarian" in diets and p["vegetarian"] is False):
            return drop("allergy") or False
        is_open = hours.is_open(p["opening_hours"], p["lat"], p["lon"], body.at, p["closed_days"])
        if is_open is False:
            return drop("closed") or False
        o.why("open" if is_open else "hours_unknown")
        if distance is not None:
            o.why("near", max(0.0, 1 - distance / 3000), metres=round(distance))
        if good := sorted(liked & set(p["cuisine"])):
            o.why("cuisine", cuisines=good)
        # OpenStreetMap says nothing about allergies: always a question to ask.
        if allergic:
            o.warnings.append({"person": ", ".join(allergic), "status": "ask"})
        if diets and not (p["vegan"] or ("vegan" not in diets and p["vegetarian"])):
            o.why("diet_unknown")
        return True

    if body.where != "home":
        for p in places:
            if p["alert"] and p["alert"]["kind"] != "renamed":
                drop("gone")
                continue
            o = Option(f"place:{p['id']}", "place", p["name"], place_id=p["id"], cuisine=p["cuisine"])
            distance = _metres(body.lat, body.lon, p["lat"], p["lon"]) if body.lat is not None and p["lat"] is not None else None
            if body.budget and p["price"] and p["price"] > body.budget:
                drop("budget")
                continue
            if not outside(o, p, distance):
                continue
            if p["favourite"]:
                o.why("favourite")
            if p["rating"]:
                o.why("rating", (p["rating"] - 3) / 1.5, n=p["rating"])
            elif p["status"] == "to_try":
                o.why("to_try")
                if p["waiting"]:
                    o.why("waiting", date=p["waiting"])
            if p["price"]:
                o.why("price", n=round(p["price"]))
            elif body.budget:
                o.why("price_unknown")
            suggest.last_time(o, max(filter(None, (p["visited_on"], eaten.get(p["id"]))), default=None), day)
            if p["id"] in planned:
                o.why("planned", date=planned[p["id"]])
            options.append(o)
        fresh_places = []
        for p in around:
            facts = {k: p[k] for k in ("osm_id", "name", "lat", "lon", "cuisine", "phone", "website", "opening_hours", "siret")}
            o = Option(f"osm:{p['osm_id']}", "place", p["name"], place_id=None, cuisine=p["cuisine"], found=facts)
            # Unknown places are many: keep those surely open.
            if hours.is_open(p["opening_hours"], p["lat"], p["lon"], body.at, p["closed_days"]) and outside(o, p, p["distance"]):
                o.why("new_place")
                if body.budget:
                    o.why("price_unknown")
                fresh_places.append(o)
        options += fresh_places

    seen = set(body.seen)
    left = [o for o in options if o.key not in seen]
    shown = suggest.choose(left, day)
    return {"options": [o.out() for o in shown], "more": len(left) > len(shown), "removed": removed}
