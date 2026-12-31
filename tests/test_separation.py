"""The promise of the whole design: a household never reaches another one's data.

Barrier 1 is the code, tested through every endpoint. Barrier 2 is PostgreSQL,
tested with queries that "forgot" their WHERE clause.
"""

import uuid
from datetime import date

import asyncpg
import pytest
from fastapi.routing import APIRoute

from conftest import OWNER_URL
from helpers import invite, link, new_household, new_recipe, ok, picture, sign_in

# Every route working inside a household, with a valid body. A new route fails
# test_every_route_is_covered until it is listed here, and is then attacked below.
SOON = str(date.today())
HOUSEHOLD_ROUTES = {
    ("PATCH", "/api/h/{household_id}"): {"name": "Hacked"},
    ("DELETE", "/api/h/{household_id}"): None,
    ("PUT", "/api/h/{household_id}/home"): {"lat": 1, "lon": 1, "label": "Hacked"},
    ("DELETE", "/api/h/{household_id}/home"): None,
    ("GET", "/api/h/{household_id}/members"): None,
    ("PATCH", "/api/h/{household_id}/members/{account_id}"): {"role": "owner"},
    ("DELETE", "/api/h/{household_id}/members/{account_id}"): None,
    ("GET", "/api/h/{household_id}/invitations"): None,
    ("POST", "/api/h/{household_id}/invitations"): {"kind": "member"},
    ("DELETE", "/api/h/{household_id}/invitations/{invitation_id}"): None,
    ("GET", "/api/h/{household_id}/links"): None,
    ("DELETE", "/api/h/{household_id}/links/{other_id}"): None,
    ("GET", "/api/h/{household_id}/recipes"): None,
    ("POST", "/api/h/{household_id}/recipes"): {"title": "Hacked"},
    ("POST", "/api/h/{household_id}/recipes/import"): {"url": "http://127.0.0.1/"},
    ("PATCH", "/api/h/{household_id}/recipes/{recipe_id}/ingredients/{ingredient_id}"): {"food": "ail"},
    ("GET", "/api/h/{household_id}/recipes/{recipe_id}"): None,
    ("PUT", "/api/h/{household_id}/recipes/{recipe_id}"): {"title": "Hacked"},
    ("DELETE", "/api/h/{household_id}/recipes/{recipe_id}"): None,
    ("POST", "/api/h/{household_id}/recipes/{recipe_id}/copy"): None,
    ("GET", "/api/h/{household_id}/recipes/{recipe_id}/shares"): None,
    ("PUT", "/api/h/{household_id}/recipes/{recipe_id}/shares/{other_id}"): None,
    ("DELETE", "/api/h/{household_id}/recipes/{recipe_id}/shares/{other_id}"): None,
    ("GET", "/api/h/{household_id}/places"): None,
    ("POST", "/api/h/{household_id}/places"): {"name": "Hacked"},
    ("GET", "/api/h/{household_id}/places/discover"): None,
    ("GET", "/api/h/{household_id}/places/search"): None,
    ("GET", "/api/h/{household_id}/places/address"): None,
    ("POST", "/api/h/{household_id}/places/link"): {"url": "https://www.openstreetmap.org/node/1"},
    ("POST", "/api/h/{household_id}/places/import/read"): None,
    ("POST", "/api/h/{household_id}/places/import"): {"places": [{"name": "Hacked"}]},
    ("GET", "/api/h/{household_id}/places/{place_id}"): None,
    ("PUT", "/api/h/{household_id}/places/{place_id}"): {"name": "Hacked"},
    ("DELETE", "/api/h/{household_id}/places/{place_id}"): None,
    ("POST", "/api/h/{household_id}/places/{place_id}/copy"): None,
    ("PUT", "/api/h/{household_id}/places/{place_id}/alert"): {"key": "Hacked"},
    ("POST", "/api/h/{household_id}/places/{place_id}/closed-days"): {"first_day": SOON, "last_day": SOON},
    ("DELETE", "/api/h/{household_id}/places/{place_id}/closed-days/{closed_id}"): None,
    ("POST", "/api/h/{household_id}/places/{place_id}/site"): None,
    ("POST", "/api/h/{household_id}/places/known/{kind}/{number}/site"): None,
    ("DELETE", "/api/h/{household_id}/places/{place_id}/site-notices/{notice_id}"): None,
    ("GET", "/api/h/{household_id}/places/{place_id}/business"): None,
    ("PUT", "/api/h/{household_id}/places/{place_id}/business"): {"siret": "1" * 14},
    ("GET", "/api/h/{household_id}/places/{place_id}/shares"): None,
    ("PUT", "/api/h/{household_id}/places/{place_id}/shares/{other_id}"): None,
    ("DELETE", "/api/h/{household_id}/places/{place_id}/shares/{other_id}"): None,
    ("POST", "/api/h/{household_id}/places/{place_id}/visits"): {"visited_on": "2026-01-01"},
    ("GET", "/api/h/{household_id}/places/known/{kind}/{number}"): None,
    ("PATCH", "/api/h/{household_id}/places/{place_id}/opinion"): {"rating": 1, "notes": "x"},
    ("POST", "/api/h/{household_id}/places/{place_id}/dishes"): {"name": "x"},
    ("PUT", "/api/h/{household_id}/places/{place_id}/dishes/{dish_id}"): {"name": "x"},
    ("DELETE", "/api/h/{household_id}/places/{place_id}/dishes/{dish_id}"): None,
    ("PUT", "/api/h/{household_id}/places/{place_id}/dishes/{dish_id}/recipe"): {"recipe_id": None},
    ("PUT", "/api/h/{household_id}/visits/{visit_id}"): {"visited_on": "2026-01-01"},
    ("DELETE", "/api/h/{household_id}/visits/{visit_id}"): None,
    ("PUT", "/api/h/{household_id}/visits/{visit_id}/dishes/{dish_id}/recipe"): {"recipe_id": None},
    ("POST", "/api/h/{household_id}/photos"): None,
    ("GET", "/api/h/{household_id}/photos/{photo_id}"): None,
    ("GET", "/api/h/{household_id}/week"): None,
    ("GET", "/api/h/{household_id}/week/events"): None,
    ("POST", "/api/h/{household_id}/week/sync"): {"changes": []},
    ("GET", "/api/h/{household_id}/week/needs"): None,
    ("POST", "/api/h/{household_id}/week/needs"): {"entries": []},
    ("GET", "/api/h/{household_id}/people"): None,
    ("POST", "/api/h/{household_id}/people"): {"name": "Hacked"},
    ("PUT", "/api/h/{household_id}/people/{person_id}"): {"name": "Hacked"},
    ("DELETE", "/api/h/{household_id}/people/{person_id}"): None,
    ("GET", "/api/h/{household_id}/recipes/{recipe_id}/people"): None,
    ("GET", "/api/h/{household_id}/tonight/rules"): None,
    ("POST", "/api/h/{household_id}/public-recipes"): {},
    ("GET", "/api/h/{household_id}/public-recipes/{public_id}"): None,
    ("POST", "/api/h/{household_id}/public-recipes/{public_id}/keep"): None,
    ("POST", "/api/h/{household_id}/tonight"): {"at": "2026-01-01T19:00:00+01:00"},
    ("GET", "/api/h/{household_id}/votes"): None,
    ("POST", "/api/h/{household_id}/votes"): {"title": "Hacked", "day": "2026-01-01", "meal": "lunch", "options": [
        {"kind": "text", "title": "a"}, {"kind": "text", "title": "b"}]},
    ("GET", "/api/h/{household_id}/votes/{vote_id}"): None,
    ("POST", "/api/h/{household_id}/votes/{vote_id}/close"): None,
    ("DELETE", "/api/h/{household_id}/votes/{vote_id}"): None,
}

SITE = "https://secret.example/"

# Valid for the routes that read them, ignored by the others.
QUERY = {"lat": 45.7, "lon": 4.8, "q": "table", "start": "2026-01-01"}

# Routes with no household in the URL. Each needs a reason to be here.
OTHER_ROUTES = {
    # Open to anyone
    ("GET", "/api/health"), ("GET", "/api/auth/gate"), ("GET", "/api/auth/config"),
    ("GET", "/api/auth/oidc/login"), ("GET", "/api/auth/oidc/callback"),
    ("POST", "/api/auth/setup"), ("POST", "/api/auth/login"), ("POST", "/api/auth/logout"),
    # The invitation token is the permission
    ("POST", "/api/auth/register"), ("POST", "/api/invitations/preview"),
    ("POST", "/api/invitations/accept"),
    # The vote link is the permission, for that vote only
    ("POST", "/api/vote/open"), ("POST", "/api/vote/cast"),
    # Only about the signed-in account
    ("GET", "/api/me"), ("PATCH", "/api/me"), ("POST", "/api/me/password"),
    ("GET", "/api/households"), ("POST", "/api/households"),
    # Reference data, common to everyone
    ("GET", "/api/foods"), ("GET", "/api/map"),
    # Administrators only; accounts, never household content
    ("GET", "/api/admin/accounts"), ("PATCH", "/api/admin/accounts/{account_id}"),
    ("POST", "/api/admin/accounts/{account_id}/reset-password"), ("POST", "/api/admin/invitations"),
}
SIGNED_OUT_OK = {r for r in OTHER_ROUTES if "/auth/" in r[1]} | {
    ("GET", "/api/health"), ("POST", "/api/invitations/preview"), ("POST", "/api/vote/open"), ("POST", "/api/vote/cast")}


@pytest.fixture(scope="module")
async def world(app, provider):
    """Alice's household, full of data. Mallory has an unrelated one."""
    alice = await sign_in(app, provider, "alice")
    mallory = await sign_in(app, provider, "mallory", groups=["miam_admin"])
    friend = await sign_in(app, provider, "friend")
    a, m = await new_household(alice, "Alice"), await new_household(mallory, "Mallory")
    f = await new_household(friend, "Friend")
    await link(alice, a, friend, f)
    recipe = await new_recipe(alice, a, "Secret stew", notes="private", ingredients=["2 oignons"])
    lines = (await ok(alice.get(f"/api/h/{a}/recipes/{recipe}")))["ingredients"]
    await ok(alice.put(f"/api/h/{a}/recipes/{recipe}/shares/{f}"))
    # A place shared with Friend, so that its share is there to attack; its visit is not shared.
    place = (await ok(alice.post(f"/api/h/{a}/places", json={"name": "Secret table", "lat": 45.7, "lon": 4.8, "website": SITE})))["id"]
    await ok(alice.put(f"/api/h/{a}/places/{place}/shares/{f}"))
    await ok(alice.post(f"/api/h/{a}/places/{place}/closed-days", json={"first_day": SOON, "last_day": SOON}))
    closed = (await ok(alice.get(f"/api/h/{a}/places/{place}")))["closed_days"][0]["id"]
    await ok(alice.put(f"/api/h/{a}/home", json={"lat": 45.7, "lon": 4.8, "label": "Secret street"}))
    owner = await asyncpg.connect(OWNER_URL)
    await owner.execute("INSERT INTO site (url) VALUES ($1) ON CONFLICT DO NOTHING", SITE)
    notice = str(await owner.fetchval("INSERT INTO site_notice (url, first_day, last_day, quote, sure) VALUES ($1, $2, $2, 'x', false) RETURNING id",
                                      SITE, date.fromisoformat(SOON)))
    await owner.close()
    photo = (await ok(alice.post(f"/api/h/{a}/photos", content=picture())))["id"]
    visit = (await ok(alice.post(f"/api/h/{a}/places/{place}/visits", json={
        "visited_on": "2026-05-01", "people": ["Alice"], "dishes": [{"name": "Soup", "photo_id": photo, "recipe_id": recipe}]})))["id"]
    dish = (await ok(alice.get(f"/api/h/{a}/places/{place}")))["visits"][0]["dishes"][0]["id"]
    # Planned and on the shopping list. Never shared, although the recipe is.
    entry, item, stock = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    await ok(alice.post(f"/api/h/{a}/week/sync", json={"changes": [
        {"id": str(uuid.uuid4()), "type": "stock.add", "stock": stock, "name": "Secret pie", "leftover": True},
        {"id": str(uuid.uuid4()), "type": "plan.add", "entry": entry, "day": str(date.today()), "meal": "dinner",
         "kind": "recipe", "recipe_id": recipe},
        {"id": str(uuid.uuid4()), "type": "item.add", "item": item, "name": "Secret cheese"}]}))
    await ok(alice.post(f"/api/h/{a}/week/needs", json={"entries": [entry]}))
    # A guest's allergies, and a running vote with an answer.
    guest = (await ok(alice.post(f"/api/h/{a}/people", json={"name": "Secret guest", "allergens": ["nuts"]})))["id"]
    vote = (await ok(alice.post(f"/api/h/{a}/votes", json={
        "title": "Secret vote", "day": str(date.today()), "meal": "dinner", "options": [
            {"kind": "recipe", "title": "Secret stew", "recipe_id": recipe},
            {"kind": "place", "title": "Secret table", "place_id": place}]})))["id"]
    seen = await ok(alice.get(f"/api/h/{a}/votes/{vote}"))
    token = seen["url"].split("#")[1]
    await ok(alice.post("/api/vote/cast", json={"token": token, "voter": "v" * 30, "name": "Ana", "marks": {
        o["id"]: "yes" for o in seen["options"]}}))
    await invite(alice, a, "member")
    invitation = (await ok(alice.get(f"/api/h/{a}/invitations")))[0]["id"]
    return {
        "alice": alice, "mallory": mallory, "a": a, "m": m, "token": token,
        "ids": {"recipe_id": recipe, "ingredient_id": lines[0]["id"], "invitation_id": invitation, "other_id": f,
                "place_id": place, "closed_id": closed, "notice_id": notice, "visit_id": visit, "dish_id": dish, "photo_id": photo,
                "entry_id": entry, "item_id": item, "stock_id": stock, "person_id": guest, "vote_id": vote, "public_id": str(uuid.uuid4()), "kind": "node", "number": "999999",
                "account_id": (await ok(alice.get("/api/me")))["id"]},
    }


def routes(app):
    def walk(items):
        for r in items:
            if isinstance(r, APIRoute):
                yield from ((m, r.path) for m in r.methods if r.path != "/{path:path}")
            elif hasattr(r, "routes"):
                yield from walk(r.routes)
    return set(walk(app.routes))


def schema_routes(app):
    """The same list from the published API, so a change in FastAPI cannot hide a route."""
    return {(m.upper(), p) for p, methods in app.openapi()["paths"].items() for m in methods}


def test_every_route_is_covered(app):
    known = set(HOUSEHOLD_ROUTES) | OTHER_ROUTES
    assert schema_routes(app) | routes(app) == known, "list new routes in this file"
    assert {r for r in known if "{household_id}" in r[1]} == set(HOUSEHOLD_ROUTES)


async def snapshot(owner, w):
    """Everything stored about Alice's household."""
    out = {}
    for table, column in [("household", "id"), ("household_home", "household_id"), ("membership", "household_id"), ("recipe", "household_id"),
                          ("invitation", "household_id"), ("household_link", "household_id"),
                          ("share_grant", "from_household_id"), ("place", "household_id"), ("visit", "household_id"),
                          ("dish", "household_id"), ("photo", "household_id"), ("ingredient", "household_id"),
                          ("plan_entry", "household_id"), ("shopping_item", "household_id"),
                          ("shopping_need", "household_id"), ("stock_item", "household_id"),
                          ("person", "household_id"), ("vote", "household_id"), ("vote_option", "household_id"),
                          ("ballot", "household_id"), ("usual_item", "household_id")]:
        rows = await owner.fetch(f"SELECT * FROM {table} WHERE {column} = $1", uuid.UUID(w["a"]))
        out[table] = sorted(str(dict(r)) for r in rows)
    out["closed_days"] = [dict(r) for r in await owner.fetch(
        "SELECT c.* FROM closed_days c JOIN place p ON p.id = c.place_id WHERE p.household_id = $1", uuid.UUID(w["a"]))]
    return out


@pytest.mark.parametrize("route", HOUSEHOLD_ROUTES, ids=lambda r: f"{r[0]} {r[1]}")
@pytest.mark.parametrize("through", ["alices_household", "own_household"])
async def test_outsider_gets_nothing(world, owner, route, through):
    """Mallory, an administrator, tries Alice's household, then Alice's ids in her own."""
    method, path = route
    if through == "own_household" and path.count("{") == 1:
        pytest.skip("no id to smuggle in")
    before = await snapshot(owner, world)
    household = world["a"] if through == "alices_household" else world["m"]
    url = path.format(household_id=household, **world["ids"])
    response = await world["mallory"].request(method, url, params=QUERY, json=HOUSEHOLD_ROUTES[route])
    assert response.status_code == 404, response.text
    assert await snapshot(owner, world) == before


@pytest.mark.parametrize("route", sorted(set(HOUSEHOLD_ROUTES) | OTHER_ROUTES - SIGNED_OUT_OK),
                         ids=lambda r: f"{r[0]} {r[1]}")
async def test_signed_out_gets_nothing(app, world, route):
    from helpers import client

    body = HOUSEHOLD_ROUTES.get(route) or {"token": "x", "name": "x", "disabled": True,
                                           "current": "x", "new": "0123456789"}
    url = route[1].format(household_id=world["a"], **world["ids"])
    response = await client(app).request(route[0], url, params=QUERY, json=body)
    assert response.status_code == 401, response.text


async def test_changes_cannot_reach_another_household(world, owner):
    """The ids of a change are in its body: the test above does not try them."""
    before, ids, m = await snapshot(owner, world), world["ids"], world["m"]
    item, entry = {"item": ids["item_id"]}, {"entry": ids["entry_id"], "day": str(date.today()), "meal": "lunch"}
    changes = [
        {"type": "item.tick", "done": True, **item}, {"type": "item.name", "name": "Hacked", **item},
        {"type": "item.delete", **item}, {"type": "item.clear", "items": [ids["item_id"]]},
        {"type": "plan.edit", "servings": 9, "title": "Hacked", **entry}, {"type": "plan.delete", **entry},
        {"type": "plan.cooked", "cooked": True, "entry": ids["entry_id"]},
        {"type": "stock.set", "name": "Hacked", "stock": ids["stock_id"]},
        {"type": "stock.remove", "stock": ids["stock_id"]}, {"type": "usual.forget", "key": "secret cheese"},
        {"type": "plan.add", "kind": "recipe", "recipe_id": ids["recipe_id"], **entry, "entry": str(uuid.uuid4())},
        {"type": "plan.add", "kind": "place", "place_id": ids["place_id"], **entry, "entry": str(uuid.uuid4())},
    ]
    state = await ok(world["mallory"].post(f"/api/h/{m}/week/sync", json={
        "changes": [{"id": str(uuid.uuid4()), **c} for c in changes]}))
    assert state["entries"] == state["items"] == state["stock"] == [] and len(state["refused"]) == 2
    # Naming Alice's recipe or leftovers inside one's own things gives no way in.
    mine, own = str(uuid.uuid4()), {"id": str(uuid.uuid4()), "type": "plan.delete"}
    state = await ok(world["mallory"].post(f"/api/h/{m}/week/sync", json={"changes": [
        {"id": str(uuid.uuid4()), "type": "stock.add", "stock": mine, "name": "Pie", "leftover": True,
         "recipe_id": ids["recipe_id"]},
        {"id": str(uuid.uuid4()), "type": "plan.add", "kind": "text", "title": "x", **entry, "entry": mine,
         "stock": ids["stock_id"]}]}))
    assert state["stock"][0]["recipe_id"] is None and state["entries"][0]["stock_id"] is None
    await ok(world["mallory"].post(f"/api/h/{m}/week/sync", json={"changes": [
        {**own, "entry": mine}, {"id": str(uuid.uuid4()), "type": "stock.remove", "stock": mine}]}))
    # Taking the same ids is allowed, and says nothing about Alice's.
    state = await ok(world["mallory"].post(f"/api/h/{m}/week/sync", json={"changes": [
        {"id": str(uuid.uuid4()), "type": "item.add", "name": "Mine", **item},
        {"id": str(uuid.uuid4()), "type": "item.delete", **item}]}))
    assert state["items"] == state["refused"] == []
    state = await ok(world["mallory"].post(f"/api/h/{m}/week/needs", json={"entries": [ids["entry_id"]]}))
    assert state["items"] == []
    assert await snapshot(owner, world) == before


# --------------------------------------------------- barrier 2: PostgreSQL


async def test_every_table_has_row_level_security(owner):
    rows = await owner.fetch(
        "SELECT relname, relrowsecurity FROM pg_class "
        "WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'p', 'v', 'm')")
    unprotected = {r["relname"] for r in rows if not r["relrowsecurity"]}
    assert unprotected == {"schema_migration"}  # not readable by the app at all


async def account_id(browser):
    return uuid.UUID((await ok(browser.get("/api/me")))["id"])


async def test_forgotten_where_clause(world):
    import db

    mallory = await account_id(world["mallory"])
    alice_id, a, m = uuid.UUID(world["ids"]["account_id"]), uuid.UUID(world["a"]), uuid.UUID(world["m"])
    # In her own household, and pretending to work in Alice's.
    for household in (m, a, None):
        async with db.tx(mallory, household) as conn:
            for table, column in [("recipe", "household_id"), ("membership", "household_id"),
                                  ("household", "id"), ("invitation", "household_id"),
                                  ("household_link", "household_id"), ("share_grant", "from_household_id"),
                                  ("place", "household_id"), ("visit", "household_id"), ("dish", "household_id"),
                                  ("photo", "household_id"), ("ingredient", "household_id"),
                                  ("food_correction", "household_id"), ("plan_entry", "household_id"),
                                  ("shopping_item", "household_id"), ("shopping_need", "household_id"),
                                  ("applied_change", "household_id"), ("stock_item", "household_id"),
                                  ("person", "household_id"), ("vote", "household_id"),
                                  ("vote_option", "household_id"), ("ballot", "household_id")]:
                assert a not in {r[column] for r in await conn.fetch(f"SELECT * FROM {table}")}, table
            assert alice_id not in {r["id"] for r in await conn.fetch("SELECT id FROM account")}
            assert await conn.fetch("SELECT * FROM session") == []
            # The closed days of a place typed by hand are not public.
            assert uuid.UUID(world["ids"]["closed_id"]) not in {r["id"] for r in await conn.fetch("SELECT id FROM closed_days")}
            assert await conn.execute("UPDATE recipe SET title = 'x' WHERE household_id <> $1", m) == "UPDATE 0"
            assert await conn.execute("DELETE FROM membership WHERE household_id <> $1", m) == "DELETE 0"
            assert await conn.execute("DELETE FROM household WHERE id <> $1", m) == "DELETE 0"


async def test_cannot_write_into_another_household(world):
    import db

    mallory, a, m = await account_id(world["mallory"]), uuid.UUID(world["a"]), uuid.UUID(world["m"])
    writes = [
        ("INSERT INTO recipe (household_id, title) VALUES ($1, 'x')", a),
        ("INSERT INTO place (household_id, name) VALUES ($1, 'x')", a),
        ("INSERT INTO photo (household_id) VALUES ($1)", a),
        ("INSERT INTO plan_entry (household_id, id, day, meal, kind, title) "
         "VALUES ($1, gen_random_uuid(), now(), 'lunch', 'text', 'x')", a),
        ("INSERT INTO shopping_item (household_id, id, name, manual) VALUES ($1, gen_random_uuid(), 'x', true)", a),
        ("INSERT INTO stock_item (household_id, id, name, place) VALUES ($1, gen_random_uuid(), 'x', 'fridge')", a),
        ("INSERT INTO person (household_id, name) VALUES ($1, 'x')", a),
        ("INSERT INTO vote (household_id, title, token, day, meal, closes_at, expires_at) "
         "VALUES ($1, 'x', 'x', now(), 'lunch', now(), now())", a),
        ("INSERT INTO vote_option (household_id, vote_id, position, kind, title) "
         f"VALUES ($1, '{world['ids']['vote_id']}', 9, 'text', 'x')", a),
        ("INSERT INTO ballot (household_id, vote_id, voter, name, marks) "
         f"VALUES ($1, '{world['ids']['vote_id']}', 'x', 'x', '{{}}')", a),
        ("INSERT INTO applied_change (household_id, id) VALUES ($1, gen_random_uuid())", a),
        ("INSERT INTO osm_place (id, name, search, kind, lat, lon) VALUES ($1::uuid::text, 'x', 'x', 'bar', 1, 1)", a),
        ("INSERT INTO membership (household_id, account_id) VALUES ($1, app_user_id())", a),
        ("INSERT INTO invitation (kind, household_id, token_hash, expires_at) "
         "VALUES ('member', $1, 'x', now())", a),
        ("INSERT INTO household_link (household_id, other_id) VALUES ($1, app_household())", a),
        ("INSERT INTO share_grant (from_household_id, to_household_id, recipe_id) "
         f"VALUES ($1, app_household(), '{world['ids']['recipe_id']}')", a),
    ]
    for sql, value in writes:
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            async with db.tx(mallory, m) as conn:
                await conn.execute(sql, value)
    # Her own recipe cannot be moved into Alice's household either.
    await new_recipe(world["mallory"], world["m"])
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        async with db.tx(mallory, m) as conn:
            await conn.execute("UPDATE recipe SET household_id = $1", a)


async def test_sign_in_context_cannot_read_content(world):
    import db

    async with db.system_tx() as conn:
        assert await conn.fetch("SELECT * FROM recipe") == []
        for table in ("share_grant", "ingredient", "food_correction", "place", "visit", "dish", "photo",
                      "plan_entry", "shopping_item", "shopping_need", "applied_change", "stock_item", "person", "vote", "vote_option",
                      "ballot"):
            assert await conn.fetch(f"SELECT * FROM {table}") == [], table


async def test_a_vote_link_opens_that_vote_only(world, owner):
    """Someone without an account, holding Alice's link, with the queries of a careless programmer."""
    import db

    a = uuid.UUID(world["a"])
    other = (await ok(world["alice"].post(f"/api/h/{a}/votes", json={
        "title": "Other vote", "day": "2026-01-01", "meal": "lunch", "options": [
            {"kind": "text", "title": "a"}, {"kind": "text", "title": "b"}]})))["id"]
    tables = {r["relname"] for r in await owner.fetch(
        "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r'")}
    async with db.vote_tx(world["token"]) as conn:
        assert [str(r["id"]) for r in await conn.fetch("SELECT id FROM vote")] == [world["ids"]["vote_id"]]
        assert len(await conn.fetch("SELECT * FROM vote_option")) == 2 and len(await conn.fetch("SELECT * FROM ballot")) == 1
        for table in tables - {"schema_migration", "vote", "vote_option", "ballot", "osm_place", "reference_state", "business"}:
            assert await conn.fetch(f"SELECT * FROM {table}") == [], table
        assert await conn.execute("UPDATE vote SET title = 'x'") == "UPDATE 0"
        assert await conn.execute("DELETE FROM ballot") == "DELETE 0"
        assert await conn.execute("DELETE FROM vote_option") == "DELETE 0"
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        async with db.vote_tx(world["token"]) as conn:
            await conn.execute("INSERT INTO ballot (vote_id, household_id, voter, name, marks) "
                               "VALUES ($1, $2, 'x', 'x', '{}')", uuid.UUID(other), a)
    for token in ("", "x", "%"):
        async with db.vote_tx(token) as conn:
            assert await conn.fetch("SELECT * FROM vote") == []
    await ok(world["alice"].delete(f"/api/h/{a}/votes/{other}"))


async def test_refuses_to_start_with_an_unsafe_role():
    import db
    from conftest import OWNER_URL

    pool = await asyncpg.create_pool(OWNER_URL, min_size=1, max_size=1)
    with pytest.raises(RuntimeError, match="row-level security"):
        await db._check_role(pool)
    await pool.close()
