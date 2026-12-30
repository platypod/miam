import pytest

from helpers import client, invite, link, new_household, new_recipe, ok, sign_in


@pytest.fixture
async def pair(app, provider):
    a, b = await sign_in(app, provider, "ana"), await sign_in(app, provider, "ben")
    return a, await new_household(a, "Ana"), b, await new_household(b, "Ben")


async def me(browser):
    return (await ok(browser.get("/api/me")))["id"]


async def test_a_person_can_be_in_two_households(pair):
    a, ha, b, hb = pair
    token = await invite(a, ha, "member")
    assert await ok(b.post("/api/invitations/preview", json={"token": token})) == {
        "kind": "member", "household": "Ana"}
    await ok(b.post("/api/invitations/accept", json={"token": token}))
    assert {(h["id"], h["role"]) for h in await ok(b.get("/api/households"))} == {
        (hb, "owner"), (ha, "member")}
    # An invitation works once.
    again = await b.post("/api/invitations/accept", json={"token": token})
    assert (again.status_code, again.json()["detail"]) == (404, "invitation_invalid")


async def test_already_member_does_not_use_up_the_invitation(pair):
    a, ha, b, _ = pair
    token = await invite(a, ha, "member")
    assert (await a.post("/api/invitations/accept", json={"token": token})).status_code == 409
    await ok(b.post("/api/invitations/accept", json={"token": token}))


async def test_expired_and_revoked_invitations(pair, owner):
    a, ha, b, _ = pair
    token = await invite(a, ha, "member")
    await owner.execute("UPDATE invitation SET expires_at = now() - interval '1 second'")
    assert (await b.post("/api/invitations/accept", json={"token": token})).status_code == 404
    token = await invite(a, ha, "member")
    pending = await ok(a.get(f"/api/h/{ha}/invitations"))
    await ok(a.delete(f"/api/h/{ha}/invitations/{pending[0]['id']}"))
    assert (await b.post("/api/invitations/accept", json={"token": token})).status_code == 404


async def test_member_rights_and_last_owner(pair):
    a, ha, b, _ = pair
    await ok(b.post("/api/invitations/accept", json={"token": await invite(a, ha, "member")}))
    for call in (b.patch(f"/api/h/{ha}", json={"name": "x"}), b.delete(f"/api/h/{ha}"),
                 b.post(f"/api/h/{ha}/invitations", json={"kind": "member"}),
                 b.patch(f"/api/h/{ha}/members/{await me(b)}", json={"role": "owner"}),
                 b.delete(f"/api/h/{ha}/members/{await me(a)}")):
        assert (await call).status_code == 403
    for call in (a.delete(f"/api/h/{ha}/members/{await me(a)}"),
                 a.patch(f"/api/h/{ha}/members/{await me(a)}", json={"role": "member"})):
        assert (await call).json()["detail"] == "last_owner"
    await ok(a.patch(f"/api/h/{ha}/members/{await me(b)}", json={"role": "owner"}))
    await ok(a.delete(f"/api/h/{ha}/members/{await me(a)}"))
    assert (await a.get(f"/api/h/{ha}/recipes")).status_code == 404


async def test_share_read_copy_unshare(pair):
    a, ha, b, hb = pair
    recipe = await new_recipe(a, ha, "Gratin", notes="v1")
    share = f"/api/h/{ha}/recipes/{recipe}/shares/{hb}"
    assert (await a.put(share)).status_code == 404  # not linked yet
    await link(a, ha, b, hb)
    assert (await b.get(f"/api/h/{hb}/recipes/{recipe}")).status_code == 404  # linked is not shared
    await ok(a.put(share))
    await ok(a.put(share))  # harmless twice

    seen = await ok(b.get(f"/api/h/{hb}/recipes/{recipe}"))
    assert (seen["title"], seen["shared_by"]) == ("Gratin", "Ana")
    # Read-only, and not theirs to pass on.
    assert (await b.put(f"/api/h/{hb}/recipes/{recipe}", json={"title": "x"})).status_code == 404
    assert (await b.delete(f"/api/h/{hb}/recipes/{recipe}")).status_code == 404
    assert (await b.put(f"/api/h/{hb}/recipes/{recipe}/shares/{ha}")).status_code == 404
    assert (await b.get(f"/api/h/{hb}/recipes/{recipe}/shares")).status_code == 404

    copy = (await ok(b.post(f"/api/h/{hb}/recipes/{recipe}/copy")))["id"]
    await ok(a.delete(share))
    assert (await b.get(f"/api/h/{hb}/recipes/{recipe}")).status_code == 404
    mine = await ok(b.get(f"/api/h/{hb}/recipes/{copy}"))
    assert (mine["title"], mine["notes"], mine["shared_by"]) == ("Gratin", "v1", None)


async def test_receiver_can_drop_a_share(pair):
    a, ha, b, hb = pair
    await link(a, ha, b, hb)
    recipe = await new_recipe(a, ha)
    await ok(a.put(f"/api/h/{ha}/recipes/{recipe}/shares/{hb}"))
    await ok(b.delete(f"/api/h/{hb}/recipes/{recipe}/shares/{hb}"))
    assert await ok(b.get(f"/api/h/{hb}/recipes")) == []


async def test_unlinking_ends_every_share(pair):
    a, ha, b, hb = pair
    await link(a, ha, b, hb)
    recipe = await new_recipe(a, ha)
    await ok(a.put(f"/api/h/{ha}/recipes/{recipe}/shares/{hb}"))
    await ok(b.delete(f"/api/h/{hb}/links/{ha}"))
    assert await ok(b.get(f"/api/h/{hb}/recipes")) == []
    assert await ok(a.get(f"/api/h/{ha}/links")) == []


async def test_link_needs_an_owner_and_two_households(pair):
    a, ha, b, hb = pair
    token = await invite(a, ha, "link")
    assert (await a.post("/api/invitations/accept",
                         json={"token": token, "household_id": ha})).json()["detail"] == "same_household"
    # Ben cannot connect a household that is not his.
    assert (await b.post("/api/invitations/accept",
                         json={"token": token, "household_id": ha})).status_code == 403
    await ok(b.post("/api/invitations/accept", json={"token": token, "household_id": hb}))


async def test_deleting_a_household_removes_its_data(pair, owner):
    a, ha, b, hb = pair
    await link(a, ha, b, hb)
    recipe = await new_recipe(a, ha)
    await ok(a.put(f"/api/h/{ha}/recipes/{recipe}/shares/{hb}"))
    await ok(a.delete(f"/api/h/{ha}"))
    assert await owner.fetchval("SELECT count(*) FROM recipe WHERE id = $1", recipe) == 0
    assert await ok(b.get(f"/api/h/{hb}/links")) == []


async def test_unsafe_source_links_are_refused(pair):
    a, ha, *_ = pair
    bad = await a.post(f"/api/h/{ha}/recipes", json={"title": "x", "source_url": "javascript:alert(1)"})
    assert bad.status_code == 422


async def test_requests_without_our_header_are_refused(app, pair):
    a, ha, *_ = pair
    response = await a.post(f"/api/h/{ha}/recipes", json={"title": "x"}, headers={"X-Miam": ""})
    assert response.status_code == 403


async def test_an_owner_who_goes_takes_no_key(pair):
    """Invitations kept by someone removed, or no longer an owner, stop working."""
    a, ha, b, _ = pair
    for go in ("remove", "demote"):
        await ok(b.post("/api/invitations/accept", json={"token": await invite(a, ha, "member")}))
        await ok(a.patch(f"/api/h/{ha}/members/{await me(b)}", json={"role": "owner"}))
        kept = await invite(b, ha, "member")
        if go == "demote":
            await ok(a.patch(f"/api/h/{ha}/members/{await me(b)}", json={"role": "member"}))
        await ok(a.delete(f"/api/h/{ha}/members/{await me(b)}"))
        assert (await b.post("/api/invitations/accept", json={"token": kept})).status_code == 404, go
