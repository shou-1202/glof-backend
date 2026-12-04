from fastapi import FastAPI

from app.routers import health, lakes, runs, jobs

app = FastAPI(title="GLOF Monitoring API")

app.include_router(health.router)
app.include_router(lakes.router)
app.include_router(runs.router)
app.include_router(jobs.router)






