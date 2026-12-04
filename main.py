import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, File, Form, UploadFile, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from db import get_db
from models import LakeRow, RunRow
from datetime import datetime


app = FastAPI(title = "GLOF Monitoring API")

class Lake(BaseModel):
    model_config = ConfigDict(from_attributes = True)#from_attributes lets pydantic build a lake from lakeRow object reading row.name and all
    
    id: int
    name: str
    latitude: float | None = None
    longitude: float | None = None
    min_lon: float | None = None
    max_lon: float | None = None
    min_lat: float | None = None
    max_lat: float | None = None

class Run(BaseModel):
    model_config = ConfigDict(from_attributes = True)

    id: str
    lake_id: int
    parent_run_id: str | None = None
    status: str
    created_at: datetime

class LakeCreate(BaseModel):
    name: str

def find_lake( db: Session ,lake_id: int) -> LakeRow:
    id = db.get(LakeRow, lake_id)
    if id is None:
        raise HTTPException(status_code=404, detail=f"Lake {lake_id} not found")

    return id

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/lakes", response_model=list[Lake])
def lakes(db: Session = Depends(get_db)):
    return db.scalars(select(LakeRow).order_by(LakeRow.id)).all() #fast api calls get_db as depends call it and passes it in this session it yields and then close it after the work
   #db.scalars run the query and return a list of lakeRow objects

@app.get("/lakes/{lake_id}", response_model=Lake)
def get_lake(lake_id: int, db: Session = Depends(get_db)):
    return find_lake(db, lake_id)

@app.post("/lakes", response_model=Lake, status_code=201)
def add_lake(lake: LakeCreate, db:Session = Depends(get_db)):
    row = LakeRow(name = lake.name)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"A lake named '{lake.name}' already exists")
    db.refresh(row) #reload it so row.id and row.created_at is filled in
    return row

@app.post("/runs", status_code=201)
def upload_data(
    lake_id: int = Form(...),
    dem: UploadFile = File(...),
    sentinel2: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    find_lake(db, lake_id)

    all_files = [dem] + sentinel2
    for f in all_files:
        if not f.filename.lower().endswith((".tif", ".tiff")):
            raise HTTPException(status_code=400, detail=f"{f.filename} is not a GeoTiff (.tif or .tiff)")


    run_id =  uuid.uuid4().hex

    run = RunRow(id=run_id, lake_id=lake_id, status="uploading")
    db.add(run)
    db.commit()

    #Create folder for every run id means for every upload
    folder = Path("data/runs") / run_id
    folder.mkdir(parents=True, exist_ok=True)

    #so for every file upload save it in folder
    try:
        for f in all_files:
            with open(folder / f.filename, "wb") as out:
                shutil.copyfileobj(f.file, out)
    except OSError:
        run.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail="Saving the uploaded file failed")

    run.status = "uploaded"
    db.commit()
    
    return {"run_id": run_id}

def find_run(db:Session , run_id: str) -> RunRow:
    run = db.get(RunRow, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    return run

@app.get("/runs/{run_id}", response_model=Run)
def get_run(run_id: str, db:Session = Depends(get_db)):
    return find_run(db, run_id)






