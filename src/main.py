"""Miam: what to eat, at home or outside."""

import asyncio
import logging
from contextlib import asynccontextmanager
from os import environ
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware

import closures
import db
import osm
from api import auth, households, people, photos, places, recipes, tonight, votes, week
from config import settings

logging.basicConfig(force=True, level=environ.get("LOG_LEVEL", "INFO"), format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("miam")
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

_tiles = urlsplit(settings.tile_url)
MAX_BODY = 35_000_000

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        f"default-src 'self'; img-src 'self' blob: data: {_tiles.scheme}://{_tiles.netloc}; style-src 'self' 'unsafe-inline'; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    ),
    # Map tile servers refuse requests that do not say which site they come from.
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Content-Type-Options": "nosniff",
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    await db.migrate()
    await db.connect()
    if await auth.setup_required():
        log.warning("No account yet. Open %s and use setup code: %s", settings.public_url, auth.setup_code)
    refreshers = [asyncio.create_task(osm.keep_fresh()), asyncio.create_task(closures.keep_fresh())]
    yield
    for refresher in refreshers:
        refresher.cancel()
    await asyncio.gather(*refreshers, return_exceptions=True)
    await db.disconnect()


app = FastAPI(title="Miam", lifespan=lifespan, docs_url="/api/docs", redoc_url=None,
              openapi_url="/api/openapi.json")

# Only carries the OpenID Connect state between leaving for the provider and
# coming back. Real sessions are in the database (api/auth.py).
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, session_cookie="miam_oidc",
                   max_age=600, same_site="lax", https_only=settings.https)


@app.middleware("http")
async def guard(request: Request, call_next):
    # Another site can make a browser send a form, but not this header.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-miam") != "1":
        response = JSONResponse({"detail": "missing_header"}, 403)
    # Refused before anything reads it. A body of unknown length is refused too.
    elif "transfer-encoding" in request.headers or int(request.headers.get("content-length") or 0) > MAX_BODY:
        response = JSONResponse({"detail": "file_too_large"}, 413)
    else:
        response = await call_next(request)
    if not request.url.path.startswith("/api/docs"):  # Swagger loads from a CDN
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.get("/api/health")
async def health():
    async with db.system_tx() as conn:
        await conn.fetchval("SELECT 1")
    return {"status": "ok", "version": environ.get("VERSION", "dev")}


app.include_router(auth.router)
app.include_router(households.router)
app.include_router(recipes.router)
app.include_router(recipes.food_router)
app.include_router(places.router)
app.include_router(places.visit_router)
app.include_router(places.map_router)
app.include_router(photos.router)
app.include_router(week.router)
app.include_router(people.router)
app.include_router(tonight.router)
app.include_router(votes.router)
app.include_router(votes.link_router)


@app.get("/{path:path}", include_in_schema=False)
async def frontend(path: str):
    """Built files, or the app itself for any other address (/login, /join...)."""
    target = (DIST / path).resolve()
    if target.is_relative_to(DIST) and target.is_file():
        # Vite puts a content hash in these names, so they never change.
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(target, headers={"Cache-Control": cache})
    if path.startswith(("api/", "assets/")):
        return JSONResponse({"detail": "not_found"}, 404)
    if not (DIST / "index.html").is_file():
        return JSONResponse({"detail": "frontend not built: make ui"}, 404)
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
