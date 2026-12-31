"""Settings, read once from the environment."""

from dataclasses import dataclass
from os import environ


def _flag(name: str, default: bool) -> bool:
    value = environ.get(name, "").strip().lower()
    return default if not value else value in ("1", "true", "yes", "on")


PLACES_URL = (
    "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/osm-france-food-service/exports/csv"
    "?delimiter=%3B&select=name,type,brand,cuisine,vegetarian,vegan,opening_hours,takeaway,siret,phone,"
    "website,meta_name_com,meta_geo_point,meta_osm_id,meta_osm_type"
)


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
    # Photos. Back this folder up together with the database.
    data_dir: str
    places_url: str
    recipe_sources: tuple[str, ...]
    geocoder_url: str
    business_url: str
    read_sites: bool
    tile_url: str
    tile_attribution: str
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
        data_dir=environ.get("DATA_DIR") or "data",
        # Set to an empty value to turn off.
        places_url=environ.get("PLACES_URL", PLACES_URL),
        recipe_sources=tuple(environ.get("RECIPE_SOURCES", "wikibooks,metro,mangerbouger").replace(",", " ").split()),
        geocoder_url=environ.get("GEOCODER_URL", "https://data.geopf.fr/geocodage").rstrip("/"),
        business_url=environ.get("BUSINESS_URL", "https://recherche-entreprises.api.gouv.fr").rstrip("/"),
        read_sites=_flag("READ_SITES", default=True),
        tile_url=environ.get("TILE_URL") or "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        tile_attribution=environ.get("TILE_ATTRIBUTION")
        or '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    )


settings = load()
