"""SQLite-backed API response cache & usage tracking to minimize paid API calls."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Optional

from app.database.db import get_connection


def make_cache_key(provider: str, query_text: str, extra: str = "") -> str:
    raw = f"{provider.lower().strip()}::{query_text.lower().strip()}::{extra.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_cached_response(
    provider: str,
    query_text: str,
    extra: str = "",
    ttl_hours: int = 24,
    db_path: Optional[Path] = None,
) -> Optional[Any]:
    """Returns cached JSON payload if present and within TTL, else None."""
    key = make_cache_key(provider, query_text, extra)
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT response_json, created_at FROM api_cache WHERE cache_key = ?",
            (key,),
        ).fetchone()
        if not row:
            return None

        created_at = datetime.fromisoformat(row["created_at"])
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) - created_at > timedelta(hours=ttl_hours):
            return None

        return json.loads(row["response_json"])
    finally:
        conn.close()


def set_cached_response(
    provider: str,
    query_text: str,
    payload: Any,
    extra: str = "",
    db_path: Optional[Path] = None,
) -> None:
    """Stores an API response in SQLite cache."""
    key = make_cache_key(provider, query_text, extra)
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_connection(db_path)
    try:
        conn.execute("DELETE FROM api_cache WHERE created_at < ?",
                     ((datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(),))
        conn.execute(
            """
            INSERT INTO api_cache (cache_key, provider, query_text, response_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                response_json = excluded.response_json,
                created_at = excluded.created_at
            """,
            (key, provider, "", json.dumps(payload, default=str), now_iso),
        )
        conn.commit()
    finally:
        conn.close()


def log_api_usage(
    provider: str,
    operation: str,
    items_count: int = 0,
    estimated_cost_usd: float = 0.0,
    run_id: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    """Records API usage in SQLite for budget visibility."""
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO usage_logs (run_id, provider, operation, items_count, estimated_cost_usd, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, provider, operation, items_count, estimated_cost_usd, now_iso),
        )
        conn.commit()
    finally:
        conn.close()
