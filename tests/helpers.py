import io
import uuid

import httpx
from PIL import Image

PASSWORD = "correct horse battery"


def client(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", headers={"X-Miam": "1"}
    )


async def ok(call, status=None):
    response = await call
    assert response.is_success, f"{response.request.method} {response.request.url}: {response.text}"
    if status:
        assert response.status_code == status
    return response.json() if response.content else None


async def sign_in(app, provider, name, **claims) -> httpx.AsyncClient:
    """Go through the whole provider flow and return the signed-in browser."""
    provider.person = {"sub": f"{name}-{uuid.uuid4().hex[:6]}", "name": name,
                       "email": f"{name}@example.test", **claims}
    browser = client(app)
    await provider_flow(browser)
    return browser


async def provider_flow(browser) -> httpx.Response:
    leave = await browser.get("/api/auth/oidc/login")
    async with httpx.AsyncClient() as outside:
        back = await outside.get(leave.headers["location"])
    return await browser.get(back.headers["location"])


async def new_household(browser, name) -> str:
    return (await ok(browser.post("/api/households", json={"name": name})))["id"]


async def invite(browser, household, kind) -> str:
    made = await ok(browser.post(f"/api/h/{household}/invitations", json={"kind": kind}))
    return made["url"].split("#")[1]


async def link(a, household_a, b, household_b) -> None:
    token = await invite(a, household_a, "link")
    await ok(b.post("/api/invitations/accept", json={"token": token, "household_id": household_b}))


async def new_recipe(browser, household, title="Soupe", **fields) -> str:
    body = {"title": title, **fields}
    return (await ok(browser.post(f"/api/h/{household}/recipes", json=body)))["id"]


def picture(size=(40, 30), form="JPEG", **options) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "orange").save(out, form, **options)
    return out.getvalue()
