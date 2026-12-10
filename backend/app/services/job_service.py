"""Persistent, account-scoped research jobs and atomic quota reservations."""
import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import secrets

from fastapi import HTTPException

from app.agents.orchestrator import NoEvidenceError, run_agent_workflow
from app.config.settings import get_settings
from app.database.db import get_connection, lock_research_writes
from app.schemas.agent import CompetitiveIntelligenceReport, ResearchHistoryItem, ResearchJobStatusResponse
from app.schemas.research import ResearchTargetInput
from app.tools.research_subject import resolve_subject
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.jobs")
ACTIVE = ("queued", "running", "cancelling")


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_job(run_id: str, owner_id: str):
    with closing(get_connection()) as db:
        row = db.execute("SELECT * FROM research_runs WHERE id = ? AND owner_id = ? AND mode = 'live'",
                         (run_id, owner_id)).fetchone()
    if row is None:
        raise HTTPException(404, "Research session not found.")
    return row


def job_status(row) -> ResearchJobStatusResponse:
    return ResearchJobStatusResponse(
        run_id=row["id"], target_name=row["target_name"], depth=row["depth"], status=row["status"],
        progress_step=row["progress_step"], error_message=row["error_message"],
        created_at=row["created_at"], updated_at=row["updated_at"],
        **json.loads(row["progress_json"]),
    )


def list_history(owner_id: str) -> list[ResearchHistoryItem]:
    with closing(get_connection()) as db:
        rows = db.execute(
            """SELECT * FROM research_runs WHERE owner_id = ? AND mode = 'live'
               ORDER BY created_at DESC""", (owner_id,),
        ).fetchall()
    return [ResearchHistoryItem(**job_status(row).model_dump(), target_type=row["target_type"],
                                saved=bool(row["saved"])) for row in rows]


def create_research_job(target: ResearchTargetInput, owner_id: str) -> tuple[ResearchJobStatusResponse, bool]:
    target = resolve_subject(target)
    cfg = get_settings()
    if not cfg.research_enabled:
        raise HTTPException(503, "Research is temporarily unavailable. Please try again later.")
    now = timestamp()
    today = now[:10]
    providers_enabled = cfg.paid_research_enabled and any((cfg.tavily_api_key, cfg.exa_api_key,
                                                          cfg.apify_api_token, cfg.gemini_api_key))
    reserve = max(cfg.paid_run_reservation_usd, cfg.apify_max_charge_usd) if providers_enabled else 0
    payload = target.model_dump_json()
    with closing(get_connection()) as db, db:
        lock_research_writes(db)
        if not db.execute("SELECT 1 FROM accounts WHERE id = ?", (owner_id,)).fetchone():
            raise HTTPException(401, "Sign in to continue.")
        active = db.execute(
            "SELECT * FROM research_runs WHERE status IN ('queued','running','cancelling') AND owner_id IS NOT NULL"
        ).fetchall()
        for row in active:
            if row["owner_id"] == owner_id:
                if row["plan_json"] == payload and row["status"] != "cancelling":
                    return job_status(row), False
                raise HTTPException(409, "Finish or cancel your current research first.")
        if len(active) >= cfg.global_concurrency:
            raise HTTPException(429, "Research is busy. Please try again in a moment.")

        db.execute("DELETE FROM research_reservations WHERE created_at < ?", (today,))
        daily = db.execute(
            """SELECT COUNT(*) AS total, COUNT(CASE WHEN owner_id = ? THEN 1 END) AS personal,
                      COALESCE(SUM(reserved_usd), 0) AS spending
               FROM research_reservations WHERE created_at >= ?""", (owner_id, today),
        ).fetchone()
        recent = db.execute(
            "SELECT COUNT(*) AS count FROM research_reservations WHERE owner_id = ? AND created_at >= ?",
            (owner_id, (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()),
        ).fetchone()["count"]
        if daily["personal"] >= cfg.daily_research_limit:
            raise HTTPException(429, "Your daily research limit has been reached.")
        if recent >= 2:
            raise HTTPException(429, "Please wait a minute before starting more research.")
        if daily["total"] >= cfg.global_daily_limit or (reserve and daily["spending"] + reserve > cfg.daily_budget_usd + 1e-9):
            raise HTTPException(429, "Research has reached its daily capacity. Please try again tomorrow.")

        run_id = secrets.token_hex(16)
        db.execute("INSERT INTO research_reservations VALUES (?, ?, ?)", (owner_id, now, reserve))
        db.execute(
            """INSERT INTO research_runs
               (id, owner_id, target_name, target_type, website_url, objective, depth, mode,
                status, progress_step, plan_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'live', 'queued', 'queued', ?, ?, ?)""",
            (run_id, owner_id, target.target_name, target.target_type, target.website_url,
             target.objective, target.depth, payload, now, now),
        )
    return job_status(read_job(run_id, owner_id)), True


def transition(run_id: str, expected: tuple[str, ...], status: str, stage: str, *,
               error=None, report=None, metrics=None) -> bool:
    placeholders = ",".join("?" for _ in expected)
    with closing(get_connection()) as db, db:
        return bool(db.execute(
            f"""UPDATE research_runs SET status = ?, progress_step = ?, updated_at = ?,
                   error_message = ?, results_json = COALESCE(?, results_json),
                   progress_json = COALESCE(?, progress_json)
                WHERE id = ? AND status IN ({placeholders})""",
            (status, stage, timestamp(), error, report,
             json.dumps(metrics) if metrics is not None else None, run_id, *expected),
        ).rowcount)


def cancel_job(run_id: str, owner_id: str) -> ResearchJobStatusResponse:
    read_job(run_id, owner_id)
    if not transition(run_id, ("queued",), "cancelled", "cancelled"):
        transition(run_id, ("running",), "cancelling", "cancelled")
    return job_status(read_job(run_id, owner_id))


async def execute_research_job(run_id: str, owner_id: str) -> None:
    if not transition(run_id, ("queued",), "running", "planning_research"):
        return
    cfg = get_settings().research_settings()
    workflow = None
    try:
        target = ResearchTargetInput.model_validate_json(read_job(run_id, owner_id)["plan_json"])
        metrics = {}

        def progress(stage: str, **values) -> None:
            metrics.update(values)
            transition(run_id, ("running",), "running", stage, metrics=metrics)

        workflow = asyncio.create_task(run_agent_workflow(run_id, target, settings=cfg, on_progress=progress))
        async with asyncio.timeout(cfg.job_timeout_seconds):
            while not workflow.done():
                await asyncio.wait({workflow}, timeout=0.5)
                if read_job(run_id, owner_id)["status"] == "cancelling":
                    return
            report = workflow.result()
        transition(run_id, ("running",), "completed", "completed", report=report.model_dump_json())
    except NoEvidenceError as exc:
        message = (
            "Some sources were temporarily unavailable and we couldn't gather enough evidence. Please try again later."
            if exc.source_failures else "We couldn't find enough relevant evidence. Try a more specific topic."
        )
        transition(run_id, ("running",), "failed", "failed", error=message)
    except TimeoutError:
        transition(run_id, ("running",), "failed", "failed",
                   error="Research took too long. Try Quick Research or narrow your topic.")
    except Exception as exc:
        logger.error("Research %s failed (%s)", run_id, type(exc).__name__)
        transition(run_id, ("running",), "failed", "failed",
                   error="We couldn't prepare the research report. Please try again.")
    finally:
        if workflow is not None and not workflow.done():
            workflow.cancel()
            await asyncio.gather(workflow, return_exceptions=True)
        transition(run_id, ("cancelling",), "cancelled", "cancelled")


def read_report(run_id: str, owner_id: str) -> CompetitiveIntelligenceReport:
    row = read_job(run_id, owner_id)
    if row["status"] != "completed" or not row["results_json"]:
        raise HTTPException(409, "This report is not ready.")
    return CompetitiveIntelligenceReport.model_validate_json(row["results_json"])
