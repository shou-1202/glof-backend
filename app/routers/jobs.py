from fastapi import APIRouter, Depends, HTTPException
from app.schemas import Job
from app.services import find_job

from sqlalchemy.orm import Session

from app.db import get_db

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/{job_id}", response_model = Job)
def get_job(job_id: int, db:Session = Depends(get_db)):
    return find_job(db, job_id)