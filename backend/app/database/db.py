"""Database connections and schema for Neon Postgres and local SQLite."""
import sqlite3
import ssl
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pg8000 import dbapi

from app.config.settings import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS research_runs (
    id TEXT PRIMARY KEY,
    target_name TEXT NOT NULL,
    target_type TEXT NOT NULL,
    website_url TEXT,
    objective TEXT,
    depth TEXT NOT NULL DEFAULT 'standard',
    mode TEXT NOT NULL DEFAULT 'live',
    status TEXT NOT NULL DEFAULT 'queued',
    progress_step TEXT DEFAULT 'initialized',
    plan_json TEXT,
    results_json TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    owner_id TEXT,
    saved INTEGER NOT NULL DEFAULT 0,
    progress_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE,
    salt TEXT NOT NULL, password_hash TEXT NOT NULL, preferences TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, owner_id TEXT NOT NULL, expires BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts (
    client TEXT NOT NULL, email TEXT NOT NULL, attempted_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_reservations (
    owner_id TEXT NOT NULL, created_at TEXT NOT NULL, reserved_usd DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS api_cache (
    cache_key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    query_text TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT,
    provider TEXT NOT NULL,
    operation TEXT NOT NULL,
    items_count INTEGER DEFAULT 0,
    estimated_cost_usd DOUBLE PRECISION DEFAULT 0.0,
    created_at TEXT NOT NULL
);
"""

INDEXES = (
    "CREATE INDEX IF NOT EXISTS research_owner ON research_runs(owner_id, created_at)",
    "CREATE INDEX IF NOT EXISTS reservation_date ON research_reservations(created_at)",
)


def connect_postgres(url: str):
    dsn = urlsplit(url)
    return dbapi.connect(
        user=unquote(dsn.username or ""),
        password=unquote(dsn.password or ""),
        host=dsn.hostname,
        port=dsn.port or 5432,
        database=unquote(dsn.path.removeprefix("/")),
        ssl_context=ssl.create_default_context(),
        timeout=10,
    )


class QueryResult:
    def __init__(self, cursor):
        self.rowcount = cursor.rowcount
        columns = [column[0] for column in cursor.description or ()]
        self.rows = iter([dict(zip(columns, row)) for row in cursor.fetchall()] if columns else [])

    def fetchone(self):
        return next(self.rows, None)

    def fetchall(self):
        return list(self.rows)


class PostgresSession:
    """Use Neon pooling for requests and scope queries to the application schema."""

    def __init__(self, url: str):
        self.connection = connect_postgres(url)
        self.started = False

    def execute(self, statement: str, parameters=()):
        with closing(self.connection.cursor()) as cursor:
            if not self.started:
                cursor.execute("SET LOCAL search_path TO researchdesk")
                self.started = True
            cursor.execute(statement.replace("?", "%s"), parameters)
            return QueryResult(cursor)

    def commit(self):
        self.connection.commit()
        self.started = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_):
        if exc_type:
            self.connection.rollback()
            self.started = False
        else:
            self.commit()

    def close(self):
        self.connection.close()


def get_connection(db_path: Path | None = None):
    cfg = get_settings()
    if db_path is None and cfg.uses_postgres:
        return PostgresSession(cfg.database_url)
    path = db_path or cfg.sqlite_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def lock_research_writes(db) -> None:
    """Serialize changes that jointly check owner quotas, active jobs and deletions."""
    if isinstance(db, PostgresSession):
        db.execute("SELECT pg_advisory_xact_lock(41982, 1)")
    else:
        db.execute("BEGIN IMMEDIATE")


def init_db(db_path: Path | None = None) -> None:
    cfg = get_settings()
    if db_path is None and cfg.uses_postgres:
        # Schema migrations use the direct connection. Routine queries use the pooled URL.
        with closing(connect_postgres(cfg.database_url_unpooled or cfg.database_url)) as conn, closing(conn.cursor()) as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(41982, 2)")
            cursor.execute("CREATE SCHEMA IF NOT EXISTS researchdesk")
            cursor.execute("SET LOCAL search_path TO researchdesk")
            for statement in SCHEMA.replace(
                "INTEGER PRIMARY KEY AUTOINCREMENT", "BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY"
            ).split(";"):
                if statement.strip():
                    cursor.execute(statement)
            for statement in INDEXES:
                cursor.execute(statement)
            conn.commit()
        return

    with closing(get_connection(db_path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(research_runs)")}
        for name, definition in {
            "owner_id": "TEXT",
            "saved": "INTEGER NOT NULL DEFAULT 0",
            "progress_json": "TEXT NOT NULL DEFAULT '{}'",
        }.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE research_runs ADD COLUMN {name} {definition}")
        for statement in INDEXES:
            conn.execute(statement)
        conn.commit()
