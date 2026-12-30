"""Settings, read once from the environment."""

from dataclasses import dataclass
from os import environ


def _flag(name: str, default: bool) -> bool:
    value = environ.get(name, "").strip().lower()
    return default if not value else value in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    # The app's own role: must not own the tables (checked at startup).
    database_url: str
    # The owner, used only to apply migrations.
    database_owner_url: str
    secret_key: str
    public_url: str
    oidc_issuer: str
    oidc_client_id: str
    oidc_client_secret: str
    oidc_name: str
    oidc_scopes: str
    oidc_groups_claim: str
    oidc_admin_group: str
    local_login: bool
    setup_code: str
    session_days: int = 30
    invitation_days: int = 7

    @property
    def oidc(self) -> bool:
        return bool(self.oidc_issuer and self.oidc_client_id)

    @property
    def https(self) -> bool:
        return self.public_url.startswith("https://")


def load() -> Settings:
    missing = [n for n in ("DATABASE_URL", "DATABASE_OWNER_URL", "SECRET_KEY") if not environ.get(n)]
    if missing:
        raise SystemExit(f"Missing settings: {', '.join(missing)}. See README.md.")
    if len(environ["SECRET_KEY"]) < 32:
        raise SystemExit("SECRET_KEY must be at least 32 characters: openssl rand -hex 32")
    issuer = environ.get("OIDC_ISSUER", "").rstrip("/")
    return Settings(
        database_url=environ["DATABASE_URL"],
        database_owner_url=environ["DATABASE_OWNER_URL"],
        secret_key=environ["SECRET_KEY"],
        public_url=environ.get("PUBLIC_URL", "http://localhost:8080").rstrip("/"),
        oidc_issuer=issuer,
        oidc_client_id=environ.get("OIDC_CLIENT_ID", ""),
        oidc_client_secret=environ.get("OIDC_CLIENT_SECRET", ""),
        oidc_name=environ.get("OIDC_NAME", "SSO"),
        oidc_scopes=environ.get("OIDC_SCOPES", "openid profile email groups"),
        oidc_groups_claim=environ.get("OIDC_GROUPS_CLAIM", "groups"),
        oidc_admin_group=environ.get("OIDC_ADMIN_GROUP", ""),
        local_login=_flag("LOCAL_LOGIN", default=not issuer),
        setup_code=environ.get("SETUP_CODE", ""),
    )


settings = load()
