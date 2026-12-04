from fastapi import FastAPI, HTTPException

app = FastAPI(title = "GLOF Monitoring API")

LAKES = [
    {"id": 1, "name": "Shako Lake", "latest_run_id": None},
    {"id": 2, "name": "Subu Lake", "latest_run_id": None},
]


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/lakes")
def lakes():
    return LAKES

@app.get("/lakes/{lake_id}")
def get_lake(lake_id: int):
    for lake in LAKES:
        if lake.get("id") == lake_id:
            return lake

    raise HTTPException(status_code=404, detail=f"Lake {lake_id} not matched")




