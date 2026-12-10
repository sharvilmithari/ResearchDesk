"""Verify managed authentication tokens and bind them to an application owner."""
from contextlib import closing
from functools import lru_cache
from urllib.parse import urlsplit

import jwt
from fastapi import HTTPException, Request
from pg8000.dbapi import IntegrityError as PostgresIntegrityError

from app.config.settings import Settings
from app.database.db import get_connection


@lru_cache(maxsize=4)
def signing_keys(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, timeout=5)


def managed_account(request: Request, cfg: Settings):
    if not cfg.neon_auth_base_url or not cfg.neon_auth_jwks_url:
        raise HTTPException(503, "Sign-in is temporarily unavailable.")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 8192:
        raise HTTPException(401, "Sign in to continue.")

    auth = urlsplit(cfg.neon_auth_base_url)
    try:
        key = signing_keys(cfg.neon_auth_jwks_url).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token, key.key, algorithms=["EdDSA"], issuer=f"{auth.scheme}://{auth.netloc}", leeway=10,
            options={"verify_aud": False, "require": ["sub", "iat", "exp", "iss"]},
        )
    except jwt.PyJWKClientConnectionError:
        raise HTTPException(503, "Sign-in is temporarily unavailable.") from None
    except jwt.PyJWTError:
        raise HTTPException(401, "Sign in to continue.") from None

    subject, email = claims["sub"], claims.get("email")
    if not subject or not isinstance(email, str) or not email or len(email) > 254:
        raise HTTPException(401, "Sign in to continue.")
    return ensure_owner(f"neon:{subject}", email.lower())


def ensure_owner(owner_id: str, email: str):
    with closing(get_connection()) as db, db:
        account = db.execute("SELECT * FROM accounts WHERE id = ?", (owner_id,)).fetchone()
        if account and account["email"] == email:
            return account
        try:
            return db.execute(
                """INSERT INTO accounts (id, email, salt, password_hash, preferences)
                   VALUES (?, ?, '', '', '{}')
                   ON CONFLICT (id) DO UPDATE SET email = excluded.email RETURNING *""",
                (owner_id, email),
            ).fetchone()
        except PostgresIntegrityError:
            raise HTTPException(409, "This email is linked to another workspace account.") from None
