"""
routes/resume_screening/screenings.py

Resume Screening endpoints.
  POST /resume-screening/screenings/upload  → HR uploads resume against selected job
  GET  /resume-screening/screenings/        → list all screenings
  GET  /resume-screening/screenings/{id}    → get single screening detail
"""

import os
import sys
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from bson import ObjectId

from tools.resume_screening.store_tool import _get_db
from workflows.resume_screening.workflow import run_resume_screening

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/resume-screening/screenings",
    tags=["Resume Screening - Screenings"]
)


def _serialize(doc: dict) -> dict:
    for key in ["_id", "candidate_id", "job_id", "resume_id"]:
        if key in doc and doc[key]:
            doc[key] = str(doc[key])
    # Remove heavy embedding vectors from response
    doc.pop("resume_embedding", None)
    doc.pop("jd_embedding", None)
    return doc


# ─────────────────────────────────────────────
# POST /resume-screening/screenings/upload
# HR uploads resume and selects job
# ─────────────────────────────────────────────

@router.post("/upload")
async def screen_uploaded_resume(
    job_id: str = Form(...),
    sender_email: str = Form(""),
    file: UploadFile = File(...),
):
    """
    HR selects a job from dropdown and uploads a resume file.
    Triggers the full screening workflow and returns the result.

    Form fields:
      - job_id:       MongoDB _id of the selected job
      - sender_email: Candidate email (optional, HR can enter manually)
      - file:         Resume PDF or DOCX
    """
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in (".pdf", ".docx", ".doc"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Only PDF and DOCX allowed."
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Validate job exists
    db = _get_db()
    try:
        job = db.jobs.find_one({"_id": ObjectId(job_id)}, {"title": 1, "jd_id": 1})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    logger.info(f"[screenings] HR upload: '{filename}' against job '{job.get('title')}'")

    # Run the full screening workflow
    result = run_resume_screening(
        source="upload",
        job_id=job_id,
        file_bytes=file_bytes,
        file_name=filename,
        sender_email=sender_email,
    )

    if result.get("error"):
        raise HTTPException(status_code=422, detail=result["error"])

    return {
        "screening_id": result.get("screening_id"),
        "candidate_id": result.get("candidate_id"),
        "job_title": job.get("title"),
        "jd_id": job.get("jd_id"),
        "status": result.get("status"),
        "final_score": result.get("final_score"),
        "skill_score": result.get("skill_score"),
        "experience_score": result.get("experience_score"),
        "education_score": result.get("education_score"),
        "semantic_similarity_score": result.get("semantic_similarity_score"),
        "evaluation_breakdown": result.get("evaluation_breakdown"),
        "llm_feedback": result.get("llm_feedback"),
    }


# ─────────────────────────────────────────────
# GET /resume-screening/screenings/
# List all screenings with candidate + job info
# ─────────────────────────────────────────────

@router.post("/gmail")
def screen_from_gmail():
    """Trigger Gmail screening from frontend."""
    logger.info("[screenings] Gmail screening triggered from frontend")
    
    result = run_resume_screening(source="gmail", job_id=None)
    
    if result.get("error"):
        raise HTTPException(status_code=422, detail=result["error"])

    return {
        "status": result.get("status"),
        "final_score": result.get("final_score"),
        "skill_score": result.get("skill_score"),
        "experience_score": result.get("experience_score"),
        "education_score": result.get("education_score"),
        "semantic_similarity_score": result.get("semantic_similarity_score"),
        "evaluation_breakdown": result.get("evaluation_breakdown"),
        "llm_feedback": result.get("llm_feedback"),
        "sender_email": result.get("sender_email"),
        "candidate_id": result.get("candidate_id"),
        "screening_id": result.get("screening_id"),
        "jd_id": result.get("jd_id"),
    }


@router.get("/")
def list_screenings(
    job_id: str = None,
    status: str = None,
    min_score: float = None,
):
    """
    List all screenings. Optionally filter by:
      - job_id:    filter by specific job
      - status:    "shortlisted" or "rejected"
      - min_score: minimum final_score threshold
    """
    db = _get_db()

    # Build filter
    query = {}
    if job_id:
        try:
            query["job_id"] = ObjectId(job_id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid job_id format.")
    if status:
        query["status"] = status
    if min_score is not None:
        query["final_score"] = {"$gte": min_score}

    screenings = list(
        db.screenings.find(query, {"resume_embedding": 0, "jd_embedding": 0})
        .sort("final_score", -1)
    )

    # Enrich with candidate name + job title
    results = []
    for s in screenings:
        s = _serialize(s)

        # Get candidate name
        try:
            candidate = db.candidates.find_one(
                {"_id": ObjectId(s["candidate_id"])},
                {"full_name": 1, "email": 1}
            )
            s["candidate_name"] = candidate.get("full_name", "Unknown") if candidate else "Unknown"
            s["candidate_email"] = candidate.get("email", "") if candidate else ""
        except Exception:
            s["candidate_name"] = "Unknown"
            s["candidate_email"] = ""

        # Get job title + jd_id
        try:
            job = db.jobs.find_one(
                {"_id": ObjectId(s["job_id"])},
                {"title": 1, "jd_id": 1}
            )
            s["job_title"] = job.get("title", "Unknown") if job else "Unknown"
            s["jd_id"] = job.get("jd_id", "") if job else ""
        except Exception:
            s["job_title"] = "Unknown"
            s["jd_id"] = ""

        results.append(s)

    return results


# ─────────────────────────────────────────────
# GET /resume-screening/screenings/{screening_id}
# Get full detail of a single screening
# ─────────────────────────────────────────────

@router.get("/{screening_id}")
def get_screening(screening_id: str):
    """Get full screening detail including feedback and breakdown."""
    db = _get_db()
    try:
        s = db.screenings.find_one(
            {"_id": ObjectId(screening_id)},
            {"resume_embedding": 0, "jd_embedding": 0}
        )
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid screening_id format.")

    if not s:
        raise HTTPException(status_code=404, detail="Screening not found.")

    s = _serialize(s)

    # Enrich with candidate info
    try:
        candidate = db.candidates.find_one({"_id": ObjectId(s["candidate_id"])})
        if candidate:
            candidate["_id"] = str(candidate["_id"])
            s["candidate"] = candidate
    except Exception:
        pass

    # Enrich with job info
    try:
        job = db.jobs.find_one(
            {"_id": ObjectId(s["job_id"])},
            {"jd_embedding": 0}
        )
        if job:
            job["_id"] = str(job["_id"])
            s["job"] = job
    except Exception:
        pass

    return s