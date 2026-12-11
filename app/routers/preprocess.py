from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import PointsParams
from app.services import find_run, find_lake, create_job, run_job, ensure_no_active_job, file_url
from app.pipeline.images import RUNS_DIR
from app.pipeline.points import (STEPS, STEP_TASKS, run_points, display_points,
                                 steps_status, step_preview)

router = APIRouter(prefix="/runs", tags=["Preprocessing"])

LaterStep = Literal["combine", "levels", "spectral"]


@router.post("/{run_id}/points", status_code=202)
def start_points(
    run_id: str,
    params: PointsParams,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    run = find_run(db, run_id)
    lake = find_lake(db, run.lake_id)
    ensure_no_active_job(db, run_id, STEPS)
    job = create_job(db, run_id, step="points", params=params.model_dump())
    background_tasks.add_task(run_job, job.id, run_points, run_id=run_id,
                              compute_step_px=params.compute_step_px, lake_name=lake.name)
    return {"job_id": job.id, "status": "queued"}


@router.get("/{run_id}/points/display")
def get_display_points(
    run_id: str,
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    across: int = Query(25, ge=5, le=200),
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    gj = display_points(run_id, date, across)
    if gj is None:
        raise HTTPException(status_code=404, detail=f"No LULC result for {date}: run LULC on Page 2 first")
    return gj


@router.get("/{run_id}/steps")
def get_steps(run_id: str, db: Session = Depends(get_db)):
    find_run(db, run_id)
    run_dir = RUNS_DIR / run_id
    return [
        {"step": s["step"], "status": s["status"],
         "files": [{"date": d, "url": file_url(run_id, p, run_dir)} for d, p in s["files"].items()]}
        for s in steps_status(run_id)
    ]


@router.post("/{run_id}/steps/{step}", status_code=202)
def start_step(
    run_id: str,
    step: LaterStep,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    run = find_run(db, run_id)
    lake = find_lake(db, run.lake_id)
    status = {s["step"]: s["status"] for s in steps_status(run_id)}
    if status[step] == "locked":
        before = STEPS[STEPS.index(step) - 1]
        raise HTTPException(status_code=409, detail=f"Run the '{before}' step first")
    ensure_no_active_job(db, run_id, STEPS)
    job = create_job(db, run_id, step=step, params={})
    background_tasks.add_task(run_job, job.id, STEP_TASKS[step], run_id=run_id, lake_name=lake.name)
    return {"job_id": job.id, "status": "queued"}


@router.get("/{run_id}/steps/{step}/preview")
def get_step_preview(
    run_id: str,
    step: LaterStep,
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    preview = step_preview(run_id, step, date)
    if preview is None:
        raise HTTPException(status_code=404, detail=f"No {step} table for {date} yet: generate that step first")
    return preview