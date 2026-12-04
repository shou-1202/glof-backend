from fastapi import APIRouter, Depends, HTTPException

router = APIRouter(tags=["Health"])

@router.get("/health")
def health():
    return {"status": "ok"}