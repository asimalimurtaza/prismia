from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database.postgres import get_db
from app.models.db_models import Interview
from app.services.interview_service import schedule_interview_pipeline

router = APIRouter(prefix="/interviews", tags=["Interview Logistics"])


@router.get("/")
def list_interviews(db: Session = Depends(get_db)):
    interviews = db.query(Interview).all()
    return interviews


@router.post("/schedule")
def schedule_interview(payload: dict):
    try:
        result = schedule_interview_pipeline(payload)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
