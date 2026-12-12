from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta, timezone
import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.account import router as account_router
from app.api.routes import router
from app.config.settings import get_settings
from app.database.db import get_connection, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if os.getenv("VERCEL") == "1" and not settings.uses_postgres:
        raise RuntimeError("Set DATABASE_URL to the pooled Postgres URL in Vercel.")
    init_db()
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=settings.job_timeout_seconds + 60)).isoformat()
    with closing(get_connection()) as db, db:
        db.execute("""UPDATE research_runs SET status = 'failed', progress_step = 'failed',
                      error_message = 'Research was interrupted. Please try again.'
                      WHERE status IN ('queued','running','cancelling') AND updated_at < ?""", (cutoff,))
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="ResearchDesk", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": "Check the fields and try again."})

    app.include_router(account_router)
    app.include_router(router)
    return app


app = create_app()
