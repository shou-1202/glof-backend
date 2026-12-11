import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, File, Form, UploadFile, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import RunRow
from app.schemas import Run
from app.services import find_lake, find_run, create_job, run_job
from app.pipeline.demo import fake_task
from app.schemas import LulcParams
from app.services import ensure_no_active_job
from app.pipeline.lulc import run_lulc

router = APIRouter(prefix="/runs", tags=["Runs"])

@router.post("", status_code=201)
def upload_data(
    lake_id: int = Form(...),
    dem: UploadFile = File(...),
    sentinel2: list[UploadFile] = File(...),
    reference: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    find_lake(db, lake_id)

    groups = {"sentinel2": sentinel2, "ref": [reference], "dem": [dem]}

    for files in groups.values():
        for f in files:
            if not f.filename.lower().endswith((".tif", ".tiff")):
                raise HTTPException(status_code=400,
                                    detail=f"{f.filename} is not a GeoTIFF (.tif or .tiff)")

    run_id = uuid.uuid4().hex
    run = RunRow(id=run_id, lake_id=lake_id, status="uploading")
    db.add(run)
    db.commit()

    folder = Path("data/runs") / run_id
    try:
        for sub, files in groups.items():
            sub_dir = folder / sub
            sub_dir.mkdir(parents=True, exist_ok=True)
            for f in files:
                with open(sub_dir / Path(f.filename).name, "wb") as out:
                    shutil.copyfileobj(f.file, out)
    except OSError:
        run.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail="Saving the uploaded files failed")

    run.status = "uploaded"
    db.commit()
    return {"run_id": run_id}

@router.get("/{run_id}", response_model=Run)
def get_run(run_id: str, db:Session = Depends(get_db)):
    return find_run(db, run_id)

@router.post("/{run_id}/test-job", status_code = 202)
def start_test_job(run_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    find_run(db, run_id)
    job = create_job(db, run_id, step="test", params={"seconds_per_step": 3})
    background_tasks.add_task(run_job, job.id, fake_task, run_id=run_id, seconds_per_step = 3)
    return {"job_id": job.id, "status":"queued"}

@router.post("/{run_id}/lulc", status_code=202)
def start_lulc(
    run_id: str,
    params: LulcParams,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    ensure_no_active_job(db, run_id, "lulc")
    job = create_job(db, run_id, step="lulc", params=params.model_dump())
    background_tasks.add_task(run_job, job.id, run_lulc, run_id=run_id, **params.model_dump())
    return {"job_id": job.id, "status":"queued"}

