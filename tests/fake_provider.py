"""The smallest OpenID Connect provider that the real login flow accepts."""

import base64
import hashlib
import time
from urllib.parse import parse_qs

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from joserfc import jwt
from joserfc.jwk import RSAKey


def create_provider(issuer: str) -> FastAPI:
    app = FastAPI()
    key = RSAKey.generate_key(2048, {"kid": "test"})
    # Tests set the person signing in, and what goes wrong.
    app.state.person = {}
    app.state.userinfo_sub = None
    pending: dict[str, dict] = {}

    @app.get("/.well-known/openid-configuration")
    def discovery():
        return {
            "issuer": issuer,
            "authorization_endpoint": f"{issuer}/authorize",
            "token_endpoint": f"{issuer}/token",
            "userinfo_endpoint": f"{issuer}/userinfo",
            "jwks_uri": f"{issuer}/jwks",
            "id_token_signing_alg_values_supported": ["RS256"],
        }

    @app.get("/jwks")
    def jwks():
        return {"keys": [key.as_dict(private=False)]}

    @app.get("/authorize")
    def authorize(request: Request):
        query = dict(request.query_params)
        code = f"code-{len(pending)}"
        pending[code] = {**query, "person": dict(app.state.person)}
        return RedirectResponse(f"{query['redirect_uri']}?code={code}&state={query['state']}")

    @app.post("/token")
    async def token(request: Request):
        form = {k: v[0] for k, v in parse_qs((await request.body()).decode()).items()}
        grant = pending.pop(form["code"])
        digest = hashlib.sha256(form["code_verifier"].encode()).digest()
        if base64.urlsafe_b64encode(digest).rstrip(b"=").decode() != grant["code_challenge"]:
            return JSONResponse({"error": "invalid_grant"}, 400)
        now = int(time.time())
        # Like Authelia: the ID token holds no profile and no groups.
        claims = {"iss": issuer, "aud": "miam", "sub": grant["person"]["sub"],
                  "nonce": grant["nonce"], "iat": now, "exp": now + 60}
        return {"access_token": "access", "token_type": "Bearer",
                "id_token": jwt.encode({"alg": "RS256", "kid": "test"}, claims, key)}

    @app.get("/userinfo")
    def userinfo():
        person = dict(app.state.person)
        if app.state.userinfo_sub:
            person["sub"] = app.state.userinfo_sub
        return person

    return app
