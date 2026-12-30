"""Database access. Every query runs in a transaction that says who is asking.

`tx` is the normal path. `system_tx` is for sign-in and invitations, where nobody
is identified yet; PostgreSQL still hides household content from it. `vote_tx` is for someone
with a vote link: they reach that vote only.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit
from uuid import UUID

import asyncpg

from config import settings

log = logging.getLogger("miam.db")
MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
_MIGRATION_LOCK = 7_426_426

_pool: asyncpg.Pool | None = None


async def migrate() -> None:
    migrations = sorted(MIGRATIONS.glob("*.sql"))
    if not migrations:
        raise RuntimeError(f"No migrations found in {MIGRATIONS}: this installation is incomplete.")
    app_role = unquote(urlsplit(settings.database_url).username or "")
    conn = await asyncpg.connect(settings.database_owner_url)
    try:
        await conn.execute("SELECT pg_advisory_lock($1)", _MIGRATION_LOCK)
        await conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migration "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        done = {r["name"] for r in await conn.fetch("SELECT name FROM schema_migration")}
        for path in migrations:
            if path.name in done:
                continue
            async with conn.transaction():
                await conn.execute(path.read_text())
                await conn.execute("INSERT INTO schema_migration (name) VALUES ($1)", path.name)
            log.info("Applied migration %s", path.name)
        role = '"' + app_role.replace('"', '""') + '"'
        await conn.execute(
            f"GRANT USAGE ON SCHEMA public TO {role};"
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role};"
            f"REVOKE ALL ON schema_migration FROM {role};"
        )
    finally:
        await conn.close()


async def _check_role(pool: asyncpg.Pool) -> None:
    """Refuse to start if the app's role would skip row-level security."""
    unsafe = await pool.fetchval(
        """
        SELECT (SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user)
            OR EXISTS (SELECT 1 FROM pg_class
                       WHERE relnamespace = 'public'::regnamespace AND relkind = 'r'
                         AND pg_has_role(current_user, relowner, 'MEMBER'))
        """
    )
    if unsafe:
        raise RuntimeError(
            "DATABASE_URL uses a role that owns the tables or bypasses row-level security. "
            "Household separation would be off, so Miam will not start. See README.md."
        )


async def connect() -> None:
    global _pool
    pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=10)
    try:
        await _check_role(pool)
    except BaseException:
        await pool.close()
        raise
    _pool = pool


async def disconnect() -> None:
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


@asynccontextmanager
async def _transaction(user: str = "", household: str = "", system: str = "off", vote: str = ""):
    assert _pool, "database not connected"
    async with _pool.acquire() as conn, conn.transaction():
        await conn.execute(
            "SELECT set_config('app.user_id', $1, true), "
            "set_config('app.household_id', $2, true), set_config('app.system', $3, true), "
            "set_config('app.vote', $4, true)",
            user, household, system, vote,
        )
        yield conn


def tx(user_id: UUID, household_id: UUID | None = None):
    return _transaction(str(user_id), str(household_id or ""))


def system_tx():
    return _transaction(system="on")


def vote_tx(token: str):
    return _transaction(vote=token)
