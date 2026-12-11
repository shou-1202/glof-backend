from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, update

from app.db import SessionLocal
from app.models import JobRow
from app.routers import health, jobs, lakes, runs, preprocess

@asynccontextmanager  #turns function into a form fastAPI expects
async def lifespan(app: FastAPI):
    with SessionLocal() as db:
        db.execute(
            update(JobRow)
            .where(JobRow.status.in_(["queued", "running"]))
            .values(
                status ="failed",
                error="Server restarted during this job; please run the step again",
                finished_at=func.now(),
            )
        )
        db.commit()
    yield  # handover control to fastAPI which then serves requests for as long as the server runs

app = FastAPI(title="GLOF Monitoring API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods = ["*"],
    allow_headers=["*"],
)
app.mount("/files", StaticFiles(directory="data/runs"), name="files")

app.include_router(preprocess.router)
app.include_router(health.router)
app.include_router(lakes.router)
app.include_router(runs.router)
app.include_router(jobs.router)






