"""Sign-in: OpenID Connect, local accounts, sessions, and account administration."""

import logging
import secrets
from datetime import timedelta
from typing import Annotated, Literal
from uuid import UUID

import asyncpg
from authlib.integrations.base_client import OAuthError
from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse
from httpx import HTTPError
from pydantic import BaseModel, Field, StringConstraints

import db
from api.deps import COOKIE, AdminAccount, CurrentAccount, current_account, error
from config import settings
from security import RateLimit, check_password, hash_password, new_token, token_hash

log = logging.getLogger("miam.auth")
router = APIRouter(prefix="/api")
sign_in_limit = RateLimit(limit=10, window=15 * 60)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Email = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[^@\s]+@[^@\s]+$", max_length=254)
]
Password = Annotated[str, Field(min_length=10, max_length=200)]

oauth = OAuth()
if settings.oidc:
    oauth.register(
        "oidc",
        client_id=settings.oidc_client_id,
        client_secret=settings.oidc_client_secret or None,
        server_metadata_url=f"{settings.oidc_issuer}/.well-known/openid-configuration",
        client_kwargs={"scope": settings.oidc_scopes, "code_challenge_method": "S256"},
    )

# Shown in the logs on a new local installation, so that only the person who runs
# the server can create the first administrator.
setup_code = settings.setup_code or secrets.token_hex(4)


def browser_language(request: Request) -> str:
    """A new account starts in the browser's language; Settings changes it later."""
    first = request.headers.get("accept-language", "fr").strip().lower()
    return "fr" if first.startswith("fr") else "en"


async def setup_required() -> bool:
    if not settings.local_login or settings.oidc:
        return False
    async with db.system_tx() as conn:
        return not await conn.fetchval("SELECT EXISTS (SELECT 1 FROM account)")


# ---------------------------------------------------------------- sessions


async def open_session(conn: asyncpg.Connection, response: Response, account_id: UUID) -> None:
    token, days = new_token(), settings.session_days
    await conn.execute("DELETE FROM session WHERE expires_at < now()")
    await conn.execute(
        "INSERT INTO session (token_hash, account_id, expires_at) VALUES ($1, $2, now() + $3)",
        token_hash(token), account_id, timedelta(days=days),
    )
    response.set_cookie(
        COOKIE, token, max_age=days * 86400, httponly=True, samesite="lax",
        secure=settings.https, path="/",
    )


@router.get("/auth/config")
async def auth_config():
    return {
        "oidc": settings.oidc,
        "oidc_name": settings.oidc_name,
        "local": settings.local_login,
        "setup_required": await setup_required(),
    }


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response):
    if token := request.cookies.get(COOKIE):
        async with db.system_tx() as conn:
            await conn.execute("DELETE FROM session WHERE token_hash = $1", token_hash(token))
    response.delete_cookie(COOKIE, path="/", secure=settings.https, httponly=True, samesite="lax")


@router.get("/auth/gate")
async def gate():
    """Where the app sends the browser when an access gate in front of Miam wants a login."""
    return RedirectResponse("/", 303)


# ---------------------------------------------------------- OpenID Connect


@router.get("/auth/oidc/login")
async def oidc_login(request: Request):
    if not settings.oidc:
        raise error(404, "not_found")
    try:
        return await oauth.oidc.authorize_redirect(
            request, f"{settings.public_url}/api/auth/oidc/callback"
        )
    except HTTPError:
        log.exception("OpenID Connect provider unreachable")
        return RedirectResponse("/login?error=oidc_unreachable", 303)


@router.get("/auth/oidc/callback")
async def oidc_callback(request: Request):
    if not settings.oidc:
        raise error(404, "not_found")
    try:
        token = await oauth.oidc.authorize_access_token(request)
        identity = dict(token.get("userinfo") or {})
        if not identity.get("sub") or not identity.get("iss"):
            raise OAuthError("invalid_token", "no verified ID token")
        # Some providers (Authelia among them) keep the profile and groups out of
        # the ID token, so ask for them, and only trust the same subject.
        metadata = await oauth.oidc.load_server_metadata()
        if metadata.get("userinfo_endpoint"):
            profile = dict(await oauth.oidc.userinfo(token=token))
            if profile.get("sub") != identity["sub"]:
                raise OAuthError("invalid_token", "userinfo is about someone else")
            identity = {**profile, "iss": identity["iss"], "sub": identity["sub"]}
    except (OAuthError, HTTPError) as exc:
        log.warning("OpenID Connect sign-in failed: %s", exc)
        return RedirectResponse("/login?error=oidc_failed", 303)

    name = str(identity.get("name") or identity.get("preferred_username") or "?")[:80]
    groups = identity.get(settings.oidc_groups_claim) or []
    is_admin = bool(settings.oidc_admin_group) and settings.oidc_admin_group in groups
    response = RedirectResponse("/", 303)
    async with db.system_tx() as conn:
        # Matched on issuer and subject only. An email address never links accounts:
        # a provider that lets people type any address could then take one over.
        row = await conn.fetchrow(
            """
            INSERT INTO account (name, email, oidc_issuer, oidc_subject, is_admin, language)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (oidc_issuer, oidc_subject)
            DO UPDATE SET email = excluded.email, is_admin = excluded.is_admin
            RETURNING id, disabled
            """,
            name, identity.get("email"), identity["iss"], identity["sub"], is_admin,
            browser_language(request),
        )
        if row["disabled"]:
            return RedirectResponse("/login?error=account_disabled", 303)
        await open_session(conn, response, row["id"])
    return response


# ---------------------------------------------------------- local accounts


class Credentials(BaseModel):
    email: Email
    password: Annotated[str, Field(max_length=200)]


class NewAccount(BaseModel):
    name: Name
    email: Email
    password: Password


class Setup(NewAccount):
    code: str


class Registration(NewAccount):
    token: str


def require_local() -> None:
    if not settings.local_login:
        raise error(404, "not_found")


async def create_local(
    conn: asyncpg.Connection, new: NewAccount, language: str, admin: bool = False
) -> UUID:
    try:
        return await conn.fetchval(
            "INSERT INTO account (name, email, password_hash, is_admin, language) "
            "VALUES ($1, $2, $3, $4, $5) RETURNING id",
            new.name, new.email, hash_password(new.password), admin, language,
        )
    except asyncpg.UniqueViolationError:
        raise error(409, "email_taken") from None


@router.post("/auth/setup", status_code=204)
async def setup(body: Setup, request: Request, response: Response):
    """Create the first administrator of a local installation."""
    require_local()
    if sign_in_limit.blocked("setup"):
        raise error(429, "too_many_attempts")
    if not secrets.compare_digest(body.code.strip().encode(), setup_code.encode()):
        sign_in_limit.hit("setup")
        raise error(403, "wrong_setup_code")
    async with db.system_tx() as conn:
        await conn.execute("LOCK TABLE account IN SHARE ROW EXCLUSIVE MODE")
        if settings.oidc or await conn.fetchval("SELECT EXISTS (SELECT 1 FROM account)"):
            raise error(404, "not_found")
        account_id = await create_local(conn, body, browser_language(request), admin=True)
        await open_session(conn, response, account_id)


@router.post("/auth/login", status_code=204)
async def login(body: Credentials, response: Response):
    require_local()
    key = body.email.lower()
    if sign_in_limit.blocked(key):
        raise error(429, "too_many_attempts")
    async with db.system_tx() as conn:
        row = await conn.fetchrow(
            "SELECT id, password_hash, disabled FROM account "
            "WHERE lower(email) = $1 AND password_hash IS NOT NULL",
            key,
        )
        if not check_password(row and row["password_hash"], body.password):
            sign_in_limit.hit(key)
            raise error(401, "wrong_credentials")
        if row["disabled"]:
            raise error(403, "account_disabled")
        sign_in_limit.clear(key)
        await open_session(conn, response, row["id"])


@router.post("/auth/register", status_code=204)
async def register(body: Registration, request: Request, response: Response):
    """Open a local account with an invitation. A household invitation also joins it."""
    require_local()
    from api.households import consume_invitation  # circular: invitations need accounts

    async with db.system_tx() as conn:
        invitation = await consume_invitation(conn, body.token, ("member", "account"))
        account_id = await create_local(conn, body, browser_language(request))
        if invitation["kind"] == "member":
            await conn.execute(
                "INSERT INTO membership (household_id, account_id) VALUES ($1, $2)",
                invitation["household_id"], account_id,
            )
        await open_session(conn, response, account_id)


# -------------------------------------------------------------- my account


class Me(BaseModel):
    id: UUID
    name: str
    email: str | None
    is_admin: bool
    language: Literal["fr", "en"]
    local: bool
    theme: str
    palette: str
    text_size: str
    start_page: str


class MeUpdate(BaseModel):
    name: Name | None = None
    language: Literal["fr", "en"] | None = None
    theme: Literal["auto", "light", "dark"] | None = None
    palette: Literal["orange", "green", "blue", "purple", "grey"] | None = None
    text_size: Literal["normal", "large", "larger"] | None = None
    start_page: Literal["week", "tonight", "shopping", "recipes", "places"] | None = None


class PasswordChange(BaseModel):
    current: Annotated[str, Field(max_length=200)]
    new: Password


@router.get("/me", response_model=Me)
async def me(account: CurrentAccount):
    return account


@router.patch("/me", response_model=Me)
async def update_me(body: MeUpdate, account: CurrentAccount, request: Request):
    async with db.tx(account.id) as conn:
        await conn.execute(
            "UPDATE account SET name = coalesce($2, name), language = coalesce($3, language), theme = coalesce($4, theme), "
            "palette = coalesce($5, palette), text_size = coalesce($6, text_size), start_page = coalesce($7, start_page) "
            "WHERE id = $1",
            account.id, body.name, body.language, body.theme, body.palette, body.text_size, body.start_page,
        )
    return await current_account(request)


@router.post("/me/password", status_code=204)
async def change_password(body: PasswordChange, account: CurrentAccount, response: Response):
    require_local()
    key = f"password:{account.id}"
    if sign_in_limit.blocked(key):
        raise error(429, "too_many_attempts")
    async with db.system_tx() as conn:
        stored = await conn.fetchval("SELECT password_hash FROM account WHERE id = $1", account.id)
        if not check_password(stored, body.current):
            sign_in_limit.hit(key)
            raise error(403, "wrong_password")
        await conn.execute(
            "UPDATE account SET password_hash = $2 WHERE id = $1",
            account.id, hash_password(body.new),
        )
        # Signs out every other device.
        await conn.execute("DELETE FROM session WHERE account_id = $1", account.id)
        await open_session(conn, response, account.id)


# ---------------------------------------------------------- administration
# An administrator manages accounts, and sees nothing of the households.


class AccountUpdate(BaseModel):
    disabled: bool


@router.get("/admin/accounts")
async def list_accounts(admin: AdminAccount):
    async with db.system_tx() as conn:
        rows = await conn.fetch(
            "SELECT id, name, email, is_admin, disabled, password_hash IS NOT NULL AS local "
            "FROM account ORDER BY lower(name), id"
        )
    return [dict(r) for r in rows]


@router.patch("/admin/accounts/{account_id}", status_code=204)
async def update_account(account_id: UUID, body: AccountUpdate, admin: AdminAccount):
    if account_id == admin.id:
        raise error(409, "not_yourself")
    async with db.system_tx() as conn:
        done = await conn.fetchval(
            "UPDATE account SET disabled = $2 WHERE id = $1 RETURNING id", account_id, body.disabled
        )
        if not done:
            raise error(404, "not_found")
        if body.disabled:
            await conn.execute("DELETE FROM session WHERE account_id = $1", account_id)
            await conn.execute("DELETE FROM invitation WHERE created_by = $1 AND used_at IS NULL", account_id)


@router.post("/admin/accounts/{account_id}/reset-password")
async def reset_password(account_id: UUID, admin: AdminAccount):
    """Give a local account a new random password, shown once to the administrator."""
    require_local()
    password = secrets.token_urlsafe(12)
    async with db.system_tx() as conn:
        done = await conn.fetchval(
            "UPDATE account SET password_hash = $2 WHERE id = $1 AND password_hash IS NOT NULL "
            "RETURNING id",
            account_id, hash_password(password),
        )
        if not done:
            raise error(404, "not_found")
        await conn.execute("DELETE FROM session WHERE account_id = $1", account_id)
    return {"password": password}


@router.post("/admin/invitations", status_code=201)
async def invite_account(admin: AdminAccount):
    require_local()
    from api.households import create_invitation

    async with db.system_tx() as conn:
        return await create_invitation(conn, "account", None, admin.id)
