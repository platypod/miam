"""A real PostgreSQL (`make db`), one fresh database per run, and a fake login provider."""

import asyncio
import socket
import tempfile
import threading
import uuid
from os import environ

import asyncpg
import pytest
import uvicorn

from fake_provider import create_provider

ADMIN_URL = environ.get("TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:55432/postgres")
DB_NAME = f"miam_test_{uuid.uuid4().hex[:8]}"
ROLE = f"{DB_NAME}_app"
HOST = ADMIN_URL.split("@")[1].rsplit("/", 1)[0]
OWNER_URL = f"{ADMIN_URL.rsplit('/', 1)[0]}/{DB_NAME}"

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PROVIDER_PORT = s.getsockname()[1]
ISSUER = f"http://127.0.0.1:{PROVIDER_PORT}"

# Must be set before the app is imported: it reads its settings once.
environ.update(
    DATABASE_URL=f"postgresql://{ROLE}:test@{HOST}/{DB_NAME}",
    DATABASE_OWNER_URL=OWNER_URL,
    SECRET_KEY="test-" * 8,
    PUBLIC_URL="http://test",
    OIDC_ISSUER=ISSUER,
    OIDC_CLIENT_ID="miam",
    OIDC_CLIENT_SECRET="provider-secret",
    OIDC_ADMIN_GROUP="miam_admin",
    LOCAL_LOGIN="true",
    # Tests load their own places and never ask the outside.
    PLACES_URL="",
    RECIPE_SOURCES="",
    GEOCODER_URL="",
    BUSINESS_URL="",
    READ_SITES="false",
    DATA_DIR=tempfile.mkdtemp(prefix="miam-test-"),
)


@pytest.fixture(scope="session")
def provider():
    app = create_provider(ISSUER)
    server = uvicorn.Server(uvicorn.Config(app, port=PROVIDER_PORT, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    yield app.state
    server.should_exit = True
    thread.join(5)


@pytest.fixture(scope="session", autouse=True)
async def app(provider):
    admin = await asyncpg.connect(ADMIN_URL)
    await admin.execute(f"CREATE DATABASE {DB_NAME}")
    await admin.execute(f"CREATE ROLE {ROLE} LOGIN PASSWORD 'test'")
    from main import app as miam

    try:
        async with miam.router.lifespan_context(miam):
            yield miam
    finally:
        await asyncio.sleep(0)
        await admin.execute(f"DROP DATABASE {DB_NAME} WITH (FORCE)")
        await admin.execute(f"DROP ROLE {ROLE}")
        await admin.close()


@pytest.fixture
async def owner():
    """The table owner: sees everything, to check what is really stored."""
    conn = await asyncpg.connect(OWNER_URL)
    yield conn
    await conn.close()
