import dataclasses

import httpx
import pytest

from helpers import PASSWORD, client, invite, new_household, ok, provider_flow, sign_in


async def test_provider_profile_admin_and_return_visit(app, provider):
    browser = await sign_in(app, provider, "zoe", sub="zoe-1", groups=["miam_admin"])
    first = await ok(browser.get("/api/me"))
    assert (first["name"], first["is_admin"], first["local"]) == ("zoe", True, False)
    # Same person later: same account, and the lost group ends the admin right.
    again = await sign_in(app, provider, "zoe", sub="zoe-1", groups=[], email="new@example.test")
    second = await ok(again.get("/api/me"))
    assert (second["id"], second["is_admin"], second["email"]) == (first["id"], False, "new@example.test")


async def test_same_email_is_not_the_same_person(app, provider):
    one = await sign_in(app, provider, "one", sub="s1", email="same@example.test")
    two = await sign_in(app, provider, "two", sub="s2", email="same@example.test")
    assert (await ok(one.get("/api/me")))["id"] != (await ok(two.get("/api/me")))["id"]


async def test_userinfo_about_someone_else_is_refused(app, provider):
    provider.person, provider.userinfo_sub = {"sub": "real", "name": "x"}, "other"
    try:
        browser = client(app)
        response = await provider_flow(browser)
    finally:
        provider.userinfo_sub = None
    assert response.headers["location"] == "/login?error=oidc_failed"
    assert (await browser.get("/api/me")).status_code == 401


async def test_callback_from_another_browser_is_refused(app, provider):
    provider.person = {"sub": "victim", "name": "x"}
    leave = await client(app).get("/api/auth/oidc/login")
    async with httpx.AsyncClient() as outside:
        back = await outside.get(leave.headers["location"])
    response = await client(app).get(back.headers["location"])
    assert response.headers["location"] == "/login?error=oidc_failed"


async def test_local_account_through_invitation(app, provider):
    host = await sign_in(app, provider, "host")
    household = await new_household(host, "Host")
    new = {"name": "Guest", "email": "Guest@Example.test", "password": PASSWORD}

    # A link invitation is not a way to open an account.
    link_token = await invite(host, household, "link")
    assert (await client(app).post("/api/auth/register", json={**new, "token": link_token})).status_code == 404

    guest = client(app)
    token = await invite(host, household, "member")
    await ok(guest.post("/api/auth/register", json={**new, "token": token}))
    assert [h["name"] for h in await ok(guest.get("/api/households"))] == ["Host"]

    # A taken address does not use up the invitation.
    token = await invite(host, household, "member")
    assert (await client(app).post("/api/auth/register", json={**new, "token": token})).status_code == 409
    await ok(host.post("/api/invitations/preview", json={"token": token}))

    other = client(app)
    assert (await other.post("/api/auth/login", json={"email": new["email"], "password": "nope"})).status_code == 401
    await ok(other.post("/api/auth/login", json={"email": "guest@example.test", "password": PASSWORD}))

    # Changing the password signs out the other devices.
    await ok(other.post("/api/me/password", json={"current": PASSWORD, "new": PASSWORD + "2"}))
    assert (await guest.get("/api/me")).status_code == 401
    assert (await other.get("/api/me")).status_code == 200
    await ok(other.post("/api/auth/logout"))
    assert (await other.get("/api/me")).status_code == 401


async def test_administration(app, provider):
    admin = await sign_in(app, provider, "root", groups=["miam_admin"])
    token = (await ok(admin.post("/api/admin/invitations")))["url"].split("#")[1]
    user = client(app)
    await ok(user.post("/api/auth/register", json={
        "name": "Lea", "email": "lea@example.test", "password": PASSWORD, "token": token}))
    assert await ok(user.get("/api/households")) == []
    lea = (await ok(user.get("/api/me")))["id"]
    assert (await user.get("/api/admin/accounts")).status_code == 403

    password = (await ok(admin.post(f"/api/admin/accounts/{lea}/reset-password")))["password"]
    assert (await user.get("/api/me")).status_code == 401
    await ok(user.post("/api/auth/login", json={"email": "lea@example.test", "password": password}))
    await ok(admin.patch(f"/api/admin/accounts/{lea}", json={"disabled": True}))
    assert (await user.get("/api/me")).status_code == 401
    blocked = await user.post("/api/auth/login", json={"email": "lea@example.test", "password": password})
    assert blocked.json()["detail"] == "account_disabled"
    # Provider accounts have no password to reset.
    root = (await ok(admin.get("/api/me")))["id"]
    assert (await admin.post(f"/api/admin/accounts/{root}/reset-password")).status_code == 404


async def test_too_many_attempts(app):
    browser, body = client(app), {"email": "nobody@example.test", "password": "x"}
    codes = [(await browser.post("/api/auth/login", json=body)).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


async def test_first_administrator(app, owner, monkeypatch):
    from api import auth, deps

    settings = dataclasses.replace(auth.settings, oidc_issuer="")
    monkeypatch.setattr(auth, "settings", settings)
    monkeypatch.setattr(deps, "settings", settings)
    await owner.execute("DELETE FROM account")
    assert (await ok(client(app).get("/api/auth/config")))["setup_required"] is True
    browser = client(app)
    body = {"name": "Boss", "email": "boss@example.test", "password": PASSWORD}
    assert (await browser.post("/api/auth/setup", json={**body, "code": "bad"})).status_code == 403
    await ok(browser.post("/api/auth/setup", json={**body, "code": auth.setup_code}))
    assert (await ok(browser.get("/api/me")))["is_admin"] is True
    # Only ever once.
    second = await client(app).post("/api/auth/setup", json={**body, "code": auth.setup_code})
    assert second.status_code == 404


async def test_turning_local_login_off_ends_local_sessions(app, provider, monkeypatch):
    from api import deps

    host = await sign_in(app, provider, "host2")
    token = await invite(host, await new_household(host, "H"), "member")
    guest = client(app)
    await ok(guest.post("/api/auth/register", json={
        "name": "G", "email": "g2@example.test", "password": PASSWORD, "token": token}))
    monkeypatch.setattr(deps, "settings", dataclasses.replace(deps.settings, local_login=False))
    assert (await guest.get("/api/me")).status_code == 401
    assert (await host.get("/api/me")).status_code == 200


async def test_new_account_follows_the_browser_language(app, provider):
    for header, expected in [("en-GB,en;q=0.9,fr;q=0.5", "en"), ("fr-FR,fr;q=0.9", "fr")]:
        provider.person = {"sub": f"lang-{expected}", "name": "L"}
        browser = client(app)
        browser.headers["Accept-Language"] = header
        await provider_flow(browser)
        assert (await ok(browser.get("/api/me")))["language"] == expected
