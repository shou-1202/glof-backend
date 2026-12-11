import shutil
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, File, Form, UploadFile, Depends, BackgroundTasks, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import RunRow
from app.schemas import Run, LulcParams, DemParams
from app.services import find_lake, find_run, create_job, run_job, ensure_no_active_job, file_url
from app.pipeline.demo import fake_task
from app.pipeline.lulc import run_lulc
from app.pipeline.dem import run_dem
from app.pipeline.images import RUNS_DIR, date_of, latlon_bounds, count_uploads
from app.pipeline.indices import lulc_summary

router = APIRouter(prefix="/runs", tags=["Runs"])




@router.post("", status_code=201)
def upload_data(
    lake_id: int = Form(...),
    dem: UploadFile = File(...),
    sentinel2: list[UploadFile] = File(...),
    reference: UploadFile = File(...),
    db: Session = Depends(get_db),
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

    folder = RUNS_DIR / run_id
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
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = Run.model_validate(find_run(db, run_id))
    run.uploads = count_uploads(run_id)
    return run


@router.post("/{run_id}/test-job", status_code=202)
def start_test_job(run_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    find_run(db, run_id)
    job = create_job(db, run_id, step="test", params={"seconds_per_step": 3})
    background_tasks.add_task(run_job, job.id, fake_task, run_id=run_id, seconds_per_step=3)
    return {"job_id": job.id, "status": "queued"}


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
    return {"job_id": job.id, "status": "queued"}


@router.get("/{run_id}/lulc/summary")
def get_lulc_summary(
    run_id: str,
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    summary = lulc_summary(run_id, date)
    if summary is None:
        raise HTTPException(status_code=404, detail=f"No LULC result for {date}: run LULC first")
    return summary


@router.post("/{run_id}/dem", status_code=202)
def start_dem(
    run_id: str,
    params: DemParams,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    ensure_no_active_job(db, run_id, "dem")
    job = create_job(db, run_id, step="dem", params=params.model_dump())
    background_tasks.add_task(run_job, job.id, run_dem, run_id=run_id, **params.model_dump())
    return {"job_id": job.id, "status": "queued"}


@router.get("/{run_id}/dates")
def list_dates(run_id: str, db: Session = Depends(get_db)):
    find_run(db, run_id)
    files = sorted((RUNS_DIR / run_id / "sentinel2").glob("*.tif"))
    return [date_of(f) for f in files]


LULC_PICTURES = [
    ("fcc",        "False colour (equalised)", "he/sentinel2/fcc_{date}.png"),
    ("ndsi",       "NDSI",                     "indices/ndsi_{date}.png"),
    ("ndsi_class", "NDSI · snow and ice",      "indices/ndsi_class_{date}.png"),
    ("ndwi",       "NDWI",                     "indices/ndwi_{date}.png"),
    ("ndwi_class", "NDWI · water",             "indices/ndwi_class_{date}.png"),
]
DEM_PICTURES = [
    ("dem",    "Original DEM"),
    ("filled", "Filled DEM"),
    ("fdir",   "Flow direction"),
    ("facc",   "Flow accumulation (log)"),
]


@router.get("/{run_id}/outputs")
def list_outputs(
    run_id: str,
    step: Literal["lulc", "dem"],
    date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    db: Session = Depends(get_db),
):
    find_run(db, run_id)
    run_dir = RUNS_DIR / run_id

    if step == "lulc":
        if date is None:
            raise HTTPException(status_code=400, detail="date is required for step=lulc")
        grid = list((run_dir / "grid" / "sentinel2").glob(f"*{date}*.tif"))
        if not grid:
            return []
        bounds = latlon_bounds(grid[0])
        outputs = []
        for name, label, rel in LULC_PICTURES:
            path = run_dir / rel.format(date=date)
            if path.exists():
                outputs.append({"name": name, "label": label, "kind": "map",
                                "url": file_url(run_id, path, run_dir),
                                "bounds": bounds, "date": date})
        return outputs

    dem_dir = run_dir / "dem_analysis"
    if not (dem_dir / "dem.tif").exists():
        return []
    bounds = latlon_bounds(dem_dir / "dem.tif")

    outputs = [
        {"name": name, "label": label, "kind": "map",
         "url": file_url(run_id, dem_dir / f"{name}.png", run_dir), "bounds": bounds}
        for name, label in DEM_PICTURES
        if (dem_dir / f"{name}.png").exists()
    ]
    streams = dem_dir / "streams.geojson"
    if streams.exists():
        url = file_url(run_id, streams, run_dir)
        outputs.append({"name": "streams", "label": "Stream network", "kind": "vector",
                        "url": url, "bounds": bounds, "style": "plain"})
        outputs.append({"name": "strahler", "label": "Strahler order", "kind": "vector",
                        "url": url, "bounds": bounds, "style": "order"})
    return outputs

