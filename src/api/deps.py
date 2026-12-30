"""Who is asking, and in which household. Shared by every router."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request

import db
from config import settings
from security import token_hash

# The __Host- prefix makes browsers refuse the cookie from any other host.
COOKIE = "__Host-miam" if settings.https else "miam"


def error(status: int, code: str) -> HTTPException:
    """`code` is translated by the frontend (src/i18n)."""
    return HTTPException(status, code)


@dataclass(frozen=True)
class Account:
    id: UUID
    name: str
    email: str | None
    is_admin: bool
    language: str
    local: bool
    theme: str
    palette: str
    text_size: str
    start_page: str


async def current_account(request: Request) -> Account:
    token = request.cookies.get(COOKIE)
    if token:
        async with db.system_tx() as conn:
            row = await conn.fetchrow(
                "SELECT a.id, a.name, a.email, a.is_admin, a.language, a.theme, a.palette, a.text_size, a.start_page, "
                "       a.password_hash IS NOT NULL AS local "
                "FROM session s JOIN account a ON a.id = s.account_id "
                "WHERE s.token_hash = $1 AND s.expires_at > now() AND NOT a.disabled",
                token_hash(token),
            )
        # Turning local login off must also end the sessions it opened.
        if row and (settings.local_login or not row["local"]):
            return Account(**row)
    raise error(401, "signed_out")


CurrentAccount = Annotated[Account, Depends(current_account)]


async def admin_account(account: CurrentAccount) -> Account:
    if not account.is_admin:
        raise error(403, "admin_only")
    return account


AdminAccount = Annotated[Account, Depends(admin_account)]


@dataclass(frozen=True)
class Household:
    """The household in the URL, once membership is confirmed."""

    id: UUID
    account: Account
    role: str

    def tx(self):
        return db.tx(self.account.id, self.id)


async def current_household(household_id: UUID, account: CurrentAccount) -> Household:
    async with db.tx(account.id, household_id) as conn:
        role = await conn.fetchval(
            "SELECT role FROM membership WHERE household_id = $1 AND account_id = $2",
            household_id, account.id,
        )
    if role is None:
        # Same answer as a household that does not exist.
        raise error(404, "not_found")
    return Household(household_id, account, role)


CurrentHousehold = Annotated[Household, Depends(current_household)]


async def owned_household(household: CurrentHousehold) -> Household:
    if household.role != "owner":
        raise error(403, "owner_only")
    return household


OwnedHousehold = Annotated[Household, Depends(owned_household)]
