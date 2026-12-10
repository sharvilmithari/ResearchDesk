"""Email and password accounts and revocable browser sessions."""
from contextlib import closing
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
from typing import Literal

from pg8000.dbapi import IntegrityError as PostgresIntegrityError

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from app.api.neon_identity import managed_account
from app.config.settings import get_settings
from app.database.db import PostgresSession, get_connection, lock_research_writes

router = APIRouter(prefix="/api/v1/account")
COOKIE = "researchdesk_session"
SESSION_SECONDS = 14 * 86400


class EmailInput(BaseModel):
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        value = email.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address.")
        return value


class Credentials(EmailInput):
    password: str = Field(min_length=12, max_length=128)


class Registration(Credentials):
    display_name: str = Field(default="", max_length=80)


class ProfileUpdate(EmailInput):
    display_name: str = Field(max_length=80)
    current_password: str = Field(default="", max_length=128)


class Preferences(BaseModel):
    display_name: str = Field(default="", max_length=80)
    theme: Literal["light", "dark", "system"] = "system"
    depth: Literal["quick", "standard", "deep"] = "standard"
    region: str = Field(default="", max_length=80)
    language: Literal["en", "hi", "es", "fr", "de", "pt"] = "en"
    report_format: Literal["pdf", "markdown", "json"] = "pdf"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=3, maxmem=64 * 1024**2).hex()


def require_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if (origin and origin not in get_settings().cors_origins) or request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "This request could not be verified.")


def current_account(request: Request):
    cfg = get_settings()
    if cfg.uses_neon_auth:
        return managed_account(request, cfg)
    token = request.cookies.get(COOKIE, "")
    if token and len(token) <= 128:
        with closing(get_connection()) as db:
            account = db.execute(
                """SELECT accounts.* FROM accounts JOIN sessions ON accounts.id = sessions.owner_id
                   WHERE sessions.token = ? AND sessions.expires > ?""",
                (digest(token), int(time.time())),
            ).fetchone()
        if account:
            return account
    raise HTTPException(401, "Sign in to continue.")


def account_payload(account) -> dict:
    return {"email": account["email"], "preferences": Preferences.model_validate_json(account["preferences"])}


def authenticate(credentials: Credentials, request: Request, response: Response, *, display_name: str | None = None) -> dict:
    cfg = get_settings()
    if cfg.uses_neon_auth:
        raise HTTPException(404, "Use managed sign-in to continue.")
    now = int(time.time())
    ip = request.client.host if request.client else "unknown"
    with closing(get_connection()) as db:
        with db:
            db.execute("DELETE FROM login_attempts WHERE attempted_at <= ?", (now - 600,))
            count = db.execute(
                "SELECT COUNT(*) AS count FROM login_attempts WHERE client = ? OR email = ?", (ip, credentials.email)
            ).fetchone()["count"]
            if count >= 12:
                raise HTTPException(429, "Too many account attempts. Please try again in a few minutes.")
            db.execute("INSERT INTO login_attempts VALUES (?, ?, ?)", (ip, credentials.email, now))
        account = db.execute("SELECT * FROM accounts WHERE email = ?", (credentials.email,)).fetchone()
        if display_name is not None:
            salt = secrets.token_hex(16)
            hashed = password_hash(credentials.password, salt)
            preferences = Preferences(display_name=display_name.strip())
            try:
                with db:
                    db.execute("INSERT INTO accounts VALUES (?, ?, ?, ?, ?)",
                               (secrets.token_hex(16), credentials.email, salt, hashed, preferences.model_dump_json()))
            except (sqlite3.IntegrityError, PostgresIntegrityError):
                raise HTTPException(409, "This email is already registered. Try signing in.") from None
            account = db.execute("SELECT * FROM accounts WHERE email = ?", (credentials.email,)).fetchone()
        else:
            computed = password_hash(credentials.password, account["salt"] if account else "00" * 16)
            if not account or not hmac.compare_digest(computed, account["password_hash"]):
                raise HTTPException(401, "The email or password is incorrect.")
        token = secrets.token_urlsafe(32)
        with db:
            db.execute("DELETE FROM sessions WHERE expires <= ? OR token = ?",
                       (now, digest(request.cookies.get(COOKIE, ""))))
            created = db.execute(
                """INSERT INTO sessions SELECT ?, id, ? FROM accounts
                   WHERE id = ? AND email = ? AND password_hash = ?""",
                (digest(token), now + SESSION_SECONDS, account["id"], account["email"], account["password_hash"]),
            ).rowcount
            if not created:
                raise HTTPException(401, "The email or password is incorrect.")
    response.delete_cookie(COOKIE, path="/api/v1")
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                        secure=cfg.app_env == "production", samesite="lax", path="/")
    return account_payload(account)


@router.post("/register", status_code=201, dependencies=[Depends(require_origin)])
def register_account(credentials: Registration, request: Request, response: Response) -> dict:
    return authenticate(credentials, request, response, display_name=credentials.display_name)


@router.post("/session", dependencies=[Depends(require_origin)])
def open_session(credentials: Credentials, request: Request, response: Response) -> dict:
    return authenticate(credentials, request, response)


@router.delete("/session", dependencies=[Depends(require_origin)], status_code=204)
def close_session(request: Request) -> Response:
    if get_settings().uses_neon_auth:
        raise HTTPException(404, "Use managed sign-out to continue.")
    with closing(get_connection()) as db, db:
        db.execute("DELETE FROM sessions WHERE token = ?", (digest(request.cookies.get(COOKIE, "")),))
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path="/api/v1")
    response.delete_cookie(COOKIE, path="/")
    return response


@router.get("")
def get_account(account=Depends(current_account)) -> dict:
    return account_payload(account)


@router.put("/profile", dependencies=[Depends(require_origin)])
def update_profile(profile: ProfileUpdate, request: Request, account=Depends(current_account)) -> dict:
    email_changed = profile.email != account["email"]
    if email_changed and get_settings().uses_neon_auth:
        raise HTTPException(409, "Your sign-in email is managed by your authentication provider.")
    if email_changed and not hmac.compare_digest(
        password_hash(profile.current_password, account["salt"]), account["password_hash"]
    ):
        raise HTTPException(403, "Enter your current password to change your sign-in email.")
    try:
        with closing(get_connection()) as db, db:
            preferences = locked_preferences(db, account["id"])
            preferences.display_name = profile.display_name.strip()
            updated = db.execute(
                """UPDATE accounts SET email = ?, preferences = ?
                   WHERE id = ? AND email = ? RETURNING *""",
                (profile.email, preferences.model_dump_json(), account["id"], account["email"]),
            ).fetchone()
            if updated is None:
                raise HTTPException(409, "Your account changed. Reload the page and try again.")
            if email_changed:
                db.execute("DELETE FROM sessions WHERE owner_id = ? AND token != ?",
                           (account["id"], digest(request.cookies.get(COOKIE, ""))))
    except (sqlite3.IntegrityError, PostgresIntegrityError):
        raise HTTPException(409, "This email is already registered.") from None
    return account_payload(updated)


def locked_preferences(db, account_id: str) -> Preferences:
    query = "SELECT preferences FROM accounts WHERE id = ?"
    if isinstance(db, PostgresSession):
        query += " FOR UPDATE"
    else:
        lock_research_writes(db)
    row = db.execute(query, (account_id,)).fetchone()
    if row is None:
        raise HTTPException(401, "Sign in to continue.")
    return Preferences.model_validate_json(row["preferences"])


@router.get("/provider")
def auth_provider():
    return {"managed": get_settings().uses_neon_auth}


@router.put("/preferences", dependencies=[Depends(require_origin)])
def set_preferences(preferences: Preferences, account=Depends(current_account)) -> dict:
    with closing(get_connection()) as db, db:
        preferences.display_name = locked_preferences(db, account["id"]).display_name
        updated = db.execute("UPDATE accounts SET preferences = ? WHERE id = ? RETURNING *",
                             (preferences.model_dump_json(), account["id"])).fetchone()
    return account_payload(updated)


@router.delete("", dependencies=[Depends(require_origin)], status_code=204)
def delete_account(credentials: Credentials, account=Depends(current_account)) -> Response:
    if get_settings().uses_neon_auth:
        raise HTTPException(409, "This account is managed by your authentication provider.")
    if credentials.email != account["email"] or not hmac.compare_digest(
        password_hash(credentials.password, account["salt"]), account["password_hash"]
    ):
        raise HTTPException(403, "The email or password is incorrect.")
    with closing(get_connection()) as db, db:
        lock_research_writes(db)
        if db.execute("SELECT 1 FROM research_runs WHERE owner_id = ? AND status IN ('queued','running','cancelling')",
                      (account["id"],)).fetchone():
            raise HTTPException(409, "Cancel active research before deleting your account.")
        db.execute("DELETE FROM research_runs WHERE owner_id = ?", (account["id"],))
        db.execute("DELETE FROM sessions WHERE owner_id = ?", (account["id"],))
        db.execute("DELETE FROM accounts WHERE id = ?", (account["id"],))
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, path="/api/v1")
    response.delete_cookie(COOKIE, path="/")
    return response
