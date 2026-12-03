from fastapi import FastAPI

app = FastAPI(title = "GLOF Monitoring API")


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/lakes")
def lakes():
    return[
  {"id": 1, "name": "Shako Lake", "latest_run_id": None},
  {"id": 2, "name": "Subu Lake", "latest_run_id": None}
  ]