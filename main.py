from fastapi import FastAPI, HTTPException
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


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/lakes", response_model=list[Lake])
def lakes():
    return LAKES

@app.get("/lakes/{lake_id}", response_model=Lake)
def get_lake(lake_id: int):
    for lake in LAKES:
        if lake.get("id") == lake_id:
            return lake

    raise HTTPException(status_code=404, detail=f"Lake {lake_id} not matched")

@app.post("/lakes", response_model=Lake, status_code=201)
def add_lake(lake: LakeCreate):
    new_id = max([l["id"] for l in LAKES], default = 0) + 1
    new_lake = {"id": new_id, "name":lake.name, "latest_run_id": None}
    LAKES. append(new_lake)
    return new_lake






