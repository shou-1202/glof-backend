from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import LakeRow, RunRow


def find_lake( db: Session ,lake_id: int) -> LakeRow:
    id = db.get(LakeRow, lake_id)
    if id is None:
        raise HTTPException(status_code=404, detail=f"Lake {lake_id} not found")

    return id

def find_run(db:Session , run_id: str) -> RunRow:
    run = db.get(RunRow, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    return run