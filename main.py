import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, File, Form, UploadFile
from pydantic import BaseModel



app = FastAPI(title = "GLOF Monitoring API")

class Lake(BaseModel):
    id: int
    name: str
    latest_run_id: str | None = None

class LakeCreate(BaseModel):
    name: str




LAKES = [
    {"id": 1, "name": "Shako Lake", "latest_run_id": None},
    {"id": 2, "name": "Subu Lake", "latest_run_id": None},
]

def find_lake(lake_id: int) -> dict:
    for lake in LAKES:
        if lake.get("id") == lake_id:
            return lake
    raise HTTPException(status_code=404, detail=f"Lake {lake_id} not found")


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/lakes", response_model=list[Lake])
def lakes():
    return LAKES

@app.get("/lakes/{lake_id}", response_model=Lake)
def get_lake(lake_id: int):
    return find_lake(lake_id)

@app.post("/lakes", response_model=Lake, status_code=201)
def add_lake(lake: LakeCreate):
    new_id = max([l["id"] for l in LAKES], default = 0) + 1
    new_lake = {"id": new_id, "name":lake.name, "latest_run_id": None}
    LAKES. append(new_lake)
    return new_lake

@app.post("/runs", status_code=201)
def upload_data(
    lake_id: int = Form(...),
    dem: UploadFile = File(...),
    sentinel2: list[UploadFile] = File(...),
):
    find_lake(lake_id)

    all_files = [dem] + sentinel2
    for f in all_files:
        if not f.filename.lower().endswith((".tif", ".tiff")):
            raise HTTPException(status_code=400, detail=f"{f.filename} is not a GeoTiff (.tif or . tiff)")


    run_id =  uuid.uuid4().hex
    #Create folder for every run id means for every upload
    folder = Path("data/runs") / run_id
    folder.mkdir(parents=True, exist_ok=True)

    #so for every file upload save it in folder
    for f in all_files:
        with open(folder / f.filename, "wb") as out:
            shutil.copyfileobj(f.file, out)

    
    return {"run_id": run_id}






