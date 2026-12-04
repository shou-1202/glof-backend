from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import LakeRow
from app.schemas import Lake, LakeCreate
from app.services import find_lake

router = APIRouter(prefix="/lakes", tags=["Lakes"])


@router.get("", response_model=list[Lake])
def lakes(db: Session = Depends(get_db)):
    return db.scalars(select(LakeRow).order_by(LakeRow.id)).all()


@router.get("/{lake_id}", response_model=Lake)
def get_lake(lake_id: int, db: Session = Depends(get_db)):
    return find_lake(db, lake_id)


@router.post("", response_model=Lake, status_code=201)
def add_lake(lake: LakeCreate, db: Session = Depends(get_db)):
    row = LakeRow(name=lake.name)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"A lake named '{lake.name}' already exists")
    db.refresh(row)
    return row

