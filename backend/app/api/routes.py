"""Public product endpoints. Operational configuration stays on the server."""
from contextlib import closing
import json
import re
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel

from app.api.account import account_payload, current_account, require_origin
from app.database.db import get_connection, lock_research_writes
from app.schemas.agent import ResearchHistoryItem, ResearchJobStatusResponse
from app.schemas.research import ResearchTargetInput
from app.services.job_service import (
    cancel_job, create_research_job, execute_research_job, job_status, list_history, read_job, read_report,
)
from app.services.report_export_service import public_report, render_report_json, render_report_markdown, render_report_pdf

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health() -> dict:
    with closing(get_connection()) as db:
        db.execute("SELECT 1")
    return {"status": "ok"}


@router.post("/research/start", response_model=ResearchJobStatusResponse, dependencies=[Depends(require_origin)])
def start(target: ResearchTargetInput, tasks: BackgroundTasks, account=Depends(current_account)):
    job, created = create_research_job(target, account["id"])
    if created:
        tasks.add_task(execute_research_job, job.run_id, account["id"])
    return job


@router.get("/research/history", response_model=list[ResearchHistoryItem])
def history(account=Depends(current_account)):
    return list_history(account["id"])


@router.get("/research/data")
def download_data(account=Depends(current_account)):
    owner = account["id"]
    with closing(get_connection()) as db:
        reports = db.execute(
            """SELECT id FROM research_runs
               WHERE owner_id = ? AND mode = 'live' AND status = 'completed'""", (owner,),
        ).fetchall()
    content = {
        "account": account_payload(account),
        "history": list_history(owner),
        "reports": [public_report(read_report(row["id"], owner)) for row in reports],
    }
    from fastapi.encoders import jsonable_encoder
    return Response(json.dumps(jsonable_encoder(content), ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="researchdesk-data.json"'})


@router.delete("/research/history", status_code=204, dependencies=[Depends(require_origin)])
def clear_history(account=Depends(current_account)):
    with closing(get_connection()) as db, db:
        lock_research_writes(db)
        if db.execute("SELECT 1 FROM research_runs WHERE owner_id = ? AND status IN ('queued','running','cancelling')",
                      (account["id"],)).fetchone():
            raise HTTPException(409, "Cancel active research before clearing your history.")
        db.execute("DELETE FROM research_runs WHERE owner_id = ?", (account["id"],))
    return Response(status_code=204)


@router.get("/research/{run_id}/status", response_model=ResearchJobStatusResponse)
def status(run_id: str, account=Depends(current_account)):
    return job_status(read_job(run_id, account["id"]))


@router.get("/research/{run_id}/results")
def results(run_id: str, account=Depends(current_account)):
    row = read_job(run_id, account["id"])
    return {**public_report(read_report(run_id, account["id"])), "saved": bool(row["saved"])}


@router.post("/research/{run_id}/cancel", response_model=ResearchJobStatusResponse, dependencies=[Depends(require_origin)])
def cancel(run_id: str, account=Depends(current_account)):
    return cancel_job(run_id, account["id"])


class SaveReport(BaseModel):
    saved: bool


@router.put("/research/{run_id}/saved", dependencies=[Depends(require_origin)])
def save(run_id: str, change: SaveReport, account=Depends(current_account)):
    read_report(run_id, account["id"])
    with closing(get_connection()) as db, db:
        db.execute("UPDATE research_runs SET saved = ? WHERE id = ? AND owner_id = ?",
                   (int(change.saved), run_id, account["id"]))
    return change


@router.delete("/research/{run_id}", status_code=204, dependencies=[Depends(require_origin)])
def delete(run_id: str, account=Depends(current_account)):
    read_job(run_id, account["id"])
    with closing(get_connection()) as db, db:
        deleted = db.execute(
            """DELETE FROM research_runs WHERE id = ? AND owner_id = ?
               AND status NOT IN ('queued','running','cancelling')""", (run_id, account["id"]),
        ).rowcount
    if not deleted:
        raise HTTPException(409, "Cancel active research before deleting it.")
    return Response(status_code=204)


@router.get("/research/{run_id}/report")
def export(run_id: str, format: Literal["pdf", "markdown", "json"] = "pdf", account=Depends(current_account)):
    report = read_report(run_id, account["id"])
    slug = re.sub(r"[^a-z0-9]+", "-", report.target_name.lower()).strip("-")[:60] or "report"
    renderer, mime, extension = {
        "pdf": (render_report_pdf, "application/pdf", "pdf"),
        "markdown": (render_report_markdown, "text/markdown", "md"),
        "json": (render_report_json, "application/json", "json"),
    }[format]
    return Response(renderer(report), media_type=mime,
                    headers={"Content-Disposition": f'attachment; filename="researchdesk-{slug}.{extension}"'})
