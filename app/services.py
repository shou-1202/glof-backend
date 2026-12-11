from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
import traceback
from datetime import datetime, timezone
from pathlib import Path

from app.db import SessionLocal

from app.models import LakeRow, RunRow, JobRow


def find_lake( db: Session ,lake_id: int) -> LakeRow:
    id = db.get(LakeRow, lake_id)
    if id is None:
        raise HTTPException(status_code=404, detail=f"Lake {lake_id} not found")

    return id

def find_run(db:Session , run_id: str) -> RunRow:
    run = db.get(RunRow, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    return run

def find_job(db: Session, job_id: int) -> JobRow:
    job = db.get(JobRow, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    return job

def create_job(db:Session, run_id: str, step: str, params: dict|None = None)-> JobRow:
    job = JobRow(run_id=run_id, step=step, params=params, status="queued", step_label="Queued")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

def run_job(job_id:int, task, **kwargs):
    db = SessionLocal()
    try:
        job = db.get(JobRow, job_id)
        job.status = "running"
        db.commit()

        def report(done: int, total:int, label:str):
            job.done_steps = done
            job.total_steps = total
            job.progress = round(done / total * 100) if total else 0
            job.step_label = label
            db.commit()

        task(report=report, **kwargs)

        job.status = "done"
        job.progress = 100
        job.step_label = "Completed"
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        job.status = "failed"
        job.error = f"{type(exc).__name__}: {exc}"
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        traceback.print_exc()
    finally:
        db.close()

# to ensure not to run second job if one job is already running
def ensure_no_active_job(db: Session, run_id: str, steps: str | list[str]) -> None:
    if isinstance(steps, str):
        steps = [steps]
    active = db.scalars(
        select(JobRow).where(
            JobRow.run_id == run_id,
            JobRow.step.in_(steps),
            JobRow.status.in_(["queued", "running"]),
        )
    ).first()
    if active:
        raise HTTPException(status_code=409,
                            detail=f"A {active.step} job is already {active.status} for this run (job {active.id})")
    
def file_url(run_id: str, path: Path, run_dir: Path) -> str:
    """URL of a run file, with its modification time as a version for the browser cache."""
    rel = path.relative_to(run_dir).as_posix()
    return f"/files/{run_id}/{rel}?v={int(path.stat().st_mtime)}"

