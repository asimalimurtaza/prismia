"""
routes/resume_screening/jobs.py

Job Description management endpoints.
  POST   /resume-screening/jobs/          → create job (text form)
  POST   /resume-screening/jobs/upload    → create job (PDF/DOCX upload)
  GET    /resume-screening/jobs/          → list all active jobs
  GET    /resume-screening/jobs/{job_id}  → get single job
  PUT    /resume-screening/jobs/{job_id}  → update job
  DELETE /resume-screening/jobs/{job_id} → soft delete
"""

import os
import sys
import random
import string
import logging
from datetime import datetime
from typing import List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from bson import ObjectId

from tools.resume_screening.parse_tool import parse_resume
from tools.resume_screening.embedding_tool import generate_embedding
from tools.resume_screening.store_tool import _get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/resume-screening/jobs", tags=["Resume Screening - Jobs"])


# ─────────────────────────────────────────────
# JD_ID Generator
# ─────────────────────────────────────────────

def generate_jd_id() -> str:
    """Generate a unique short JD ID e.g. JD_X7K2P"""
    chars = string.ascii_uppercase + string.digits
    while True:
        suffix = "".join(random.choices(chars, k=5))
        jd_id = f"JD_{suffix}"
        # Ensure uniqueness in DB
        db = _get_db()
        if not db.jobs.find_one({"jd_id": jd_id}):
            return jd_id


# ─────────────────────────────────────────────
# Pydantic Models
# ─────────────────────────────────────────────

class JobCreate(BaseModel):
    title: str
    description: str
    required_skills: List[str]
    min_experience_years: float
    education_requirement: str


class JobUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    required_skills: Optional[List[str]] = None
    min_experience_years: Optional[float] = None
    education_requirement: Optional[str] = None
    is_active: Optional[bool] = None


def _serialize(job: dict) -> dict:
    job["_id"] = str(job["_id"])
    return job


# ─────────────────────────────────────────────
# POST /resume-screening/jobs/
# Create job by typing/pasting JD
# ─────────────────────────────────────────────

@router.post("/")
def create_job(job: JobCreate):
    db = _get_db()
    jd_id = generate_jd_id()
    logger.info(f"[jobs] Creating job: '{job.title}' with ID: {jd_id}")

    try:
        jd_embedding = generate_embedding(job.description)
    except Exception as e:
        logger.warning(f"[jobs] Embedding failed: {e}")
        jd_embedding = None

    doc = {
        "jd_id": jd_id,
        "title": job.title,
        "description": job.description,
        "required_skills": [s.strip() for s in job.required_skills],
        "min_experience_years": job.min_experience_years,
        "education_requirement": job.education_requirement,
        "jd_embedding": jd_embedding,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }

    result = db.jobs.insert_one(doc)
    logger.info(f"[jobs] Job created: {result.inserted_id}")

    return {
        "job_id": str(result.inserted_id),
        "jd_id": jd_id,
        "title": job.title,
        "message": "Job created successfully. Share JD_ID with candidates.",
    }


# ─────────────────────────────────────────────
# POST /resume-screening/jobs/upload
# Create job by uploading PDF/DOCX
# ─────────────────────────────────────────────

from typing import Optional
from fastapi import UploadFile, File, Form, HTTPException
from datetime import datetime
import os
import logging

from tools.resume_screening.parse_tool import parse_resume
from tools.resume_screening.embedding_tool import generate_embedding
from tools.resume_screening.store_tool import _get_db
from tools.resume_screening.extract_jd_tool import extract_jd_data  # ✅ NEW IMPORT

logger = logging.getLogger(__name__)


from tools.resume_screening.extract_jd_tool import extract_jd_data


@router.post("/upload")
async def upload_jd(
    title: str = Form(default=""),
    required_skills: str = Form(default=""),
    min_experience_years: float = Form(default=None),
    education_requirement: str = Form(default=""),
    file: UploadFile = File(...)
):
    db = _get_db()

    # ─────────────────────────────
    # Validate file
    # ─────────────────────────────
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()

    if ext not in (".pdf", ".docx", ".doc"):
        raise HTTPException(400, "Only PDF/DOCX allowed")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, "Empty file uploaded")

    # ─────────────────────────────
    # Parse PDF → text
    # ─────────────────────────────
    try:
        raw_text = parse_resume(file_bytes, filename)
    except Exception as e:
        raise HTTPException(422, f"PDF parsing failed: {str(e)}")

    # ─────────────────────────────
    # LLM extraction (YOUR REAL TOOL)
    # ─────────────────────────────
    try:
        extracted = extract_jd_data(raw_text)
    except Exception as e:
        raise HTTPException(422, f"JD extraction failed: {str(e)}")

    # ─────────────────────────────
    # Merge logic (manual overrides optional)
    # ─────────────────────────────

    manual_skills = [
        s.strip() for s in required_skills.split(",") if s.strip()
    ]

    final_title = title.strip() or extracted["title"]

    final_skills = manual_skills if manual_skills else extracted["required_skills"]

    final_experience = (
        min_experience_years
        if min_experience_years is not None
        else extracted["min_experience_years"]
    )

    final_education = (
        education_requirement.strip()
        if education_requirement.strip()
        else extracted["education_requirement"]
    )

    # ─────────────────────────────
    # Embedding
    # ─────────────────────────────
    try:
        jd_embedding = generate_embedding(raw_text)
    except Exception as e:
        logger.warning(f"Embedding failed: {e}")
        jd_embedding = None

    jd_id = generate_jd_id()

    # ─────────────────────────────
    # Save job
    # ─────────────────────────────
    doc = {
        "jd_id": jd_id,
        "title": final_title,
        "description": raw_text,

        "required_skills": final_skills,
        "min_experience_years": final_experience,
        "education_requirement": final_education,

        "source_file": filename,
        "jd_embedding": jd_embedding,

        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }

    result = db.jobs.insert_one(doc)

    return {
        "job_id": str(result.inserted_id),
        "jd_id": jd_id,
        "title": final_title,
        "message": "Job created successfully via AI extraction"
    }

# ─────────────────────────────────────────────
# GET /resume-screening/jobs/
# List all active jobs
# ─────────────────────────────────────────────

@router.get("/")
def list_jobs():
    db = _get_db()
    jobs = list(
        db.jobs.find({"is_active": True}, {"jd_embedding": 0})
        .sort("created_at", -1)
    )
    return [_serialize(j) for j in jobs]


# ─────────────────────────────────────────────
# GET /resume-screening/jobs/{job_id}
# Get single job
# ─────────────────────────────────────────────

@router.get("/{job_id}")
def get_job(job_id: str):
    db = _get_db()
    try:
        job = db.jobs.find_one({"_id": ObjectId(job_id)}, {"jd_embedding": 0})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return _serialize(job)


# ─────────────────────────────────────────────
# PUT /resume-screening/jobs/{job_id}
# Update job
# ─────────────────────────────────────────────

@router.put("/{job_id}")
def update_job(job_id: str, updates: JobUpdate):
    db = _get_db()
    try:
        oid = ObjectId(job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")

    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update.")

    if "description" in update_data:
        try:
            update_data["jd_embedding"] = generate_embedding(update_data["description"])
        except Exception as e:
            logger.warning(f"[jobs] Re-embedding failed: {e}")

    update_data["updated_at"] = datetime.utcnow()
    result = db.jobs.update_one({"_id": oid}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return {"job_id": job_id, "message": "Job updated successfully"}


# ─────────────────────────────────────────────
# DELETE /resume-screening/jobs/{job_id}
# Soft delete
# ─────────────────────────────────────────────

@router.delete("/{job_id}")
def delete_job(job_id: str):
    db = _get_db()
    try:
        oid = ObjectId(job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")

    result = db.jobs.update_one(
        {"_id": oid},
        {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return {"job_id": job_id, "message": "Job deactivated successfully"}



@router.patch("/{job_id}/toggle")
def toggle_job_status(job_id: str):
    db = _get_db()

    try:
        oid = ObjectId(job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")

    job = db.jobs.find_one({"_id": oid})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    new_status = not job.get("is_active", True)

    db.jobs.update_one(
        {"_id": oid},
        {
            "$set": {
                "is_active": new_status,
                "updated_at": datetime.utcnow()
            }
        }
    )

    return {
        "job_id": job_id,
        "is_active": new_status,
        "message": "Job status updated successfully"
    }