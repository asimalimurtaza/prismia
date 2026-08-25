from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database.postgres import get_db
from app.models.db_models import Job
from app.models.schemas import JobCreate, JobResponse

router = APIRouter(prefix="/jobs", tags=["Job Requisitions"])


@router.get("/", response_model=List[JobResponse])
def list_jobs(db: Session = Depends(get_db)):
    jobs = db.query(Job).filter(Job.status == "open").all()
    return jobs


@router.post("/", response_model=JobResponse)
def create_job(job_in: JobCreate, db: Session = Depends(get_db)):
    new_job = Job(
        title=job_in.title,
        department=job_in.department,
        description=job_in.description,
        status="open"
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job
