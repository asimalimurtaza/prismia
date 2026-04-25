"""
tools/resume_screening/store_tool.py

MongoDB persistence for candidates, resumes, and screenings.
Handles duplicate prevention and upsert logic.
"""

import os
import logging
from datetime import datetime
from typing import Optional, Tuple

from pymongo import MongoClient, errors
from bson import ObjectId

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB_NAME", "prismia")

_client: Optional[MongoClient] = None


def _get_db():
    global _client
    if _client is None:
        logger.info("[store_tool] Connecting to MongoDB...")
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return _client[DB_NAME]


# ─────────────────────────────────────────────
# Candidate
# ─────────────────────────────────────────────

def upsert_candidate(email: str, full_name: str, phone: Optional[str], source: str) -> Tuple[str, bool]:
    """
    Insert a new candidate or return existing one by email.

    Returns:
        (candidate_id: str, is_new: bool)
    """
    db = _get_db()
    email = email.lower().strip()
    now = datetime.utcnow()

    existing = db.candidates.find_one({"email": email})
    if existing:
        logger.info(f"[store_tool] Existing candidate found: {existing['_id']} ({email})")
        return str(existing["_id"]), False

    doc = {
        "email": email,
        "full_name": full_name,
        "phone": phone,
        "source": source,
        "created_at": now,
        "updated_at": now,
    }
    result = db.candidates.insert_one(doc)
    logger.info(f"[store_tool] New candidate created: {result.inserted_id} ({email})")
    return str(result.inserted_id), True


# ─────────────────────────────────────────────
# Resume
# ─────────────────────────────────────────────

def store_resume(candidate_id: str, raw_text: str, file_name: str,
                 file_source: str, parsed_data: dict,
                 embedding: Optional[list] = None) -> str:
    """
    Store a resume document. Always inserts a new record (versioning allowed).

    Returns:
        resume_id: str
    """
    db = _get_db()
    doc = {
        "candidate_id": ObjectId(candidate_id),
        "raw_text": raw_text,
        "file_name": file_name,
        "file_source": file_source,
        "parsed_data": parsed_data,
        "resume_embedding": embedding,
        "created_at": datetime.utcnow(),
    }
    result = db.resumes.insert_one(doc)
    logger.info(f"[store_tool] Resume stored: {result.inserted_id} for candidate {candidate_id}")
    return str(result.inserted_id)


# ─────────────────────────────────────────────
# Job
# ─────────────────────────────────────────────

def fetch_job(job_id: str) -> Optional[dict]:
    """Fetch a job document by its string ID."""
    db = _get_db()
    try:
        job = db.jobs.find_one({"_id": ObjectId(job_id)})
    except Exception as e:
        logger.error(f"[store_tool] Invalid job_id '{job_id}': {e}")
        return None

    if not job:
        logger.warning(f"[store_tool] Job not found: {job_id}")
        return None

    job["_id"] = str(job["_id"])  # serialize ObjectId
    logger.info(f"[store_tool] Fetched job: '{job.get('title', 'N/A')}'")
    return job


# ─────────────────────────────────────────────
# Screening
# ─────────────────────────────────────────────

def store_screening(
    candidate_id: str,
    job_id: str,
    resume_id: str,
    scores: dict,
    status: str,
    evaluation_breakdown: dict,
    llm_feedback: str,
    resume_embedding: Optional[list] = None,
    jd_embedding: Optional[list] = None,
) -> str:
    """
    Store a screening record. Enforces uniqueness per candidate + job
    by using upsert (update if exists, insert if not).

    Returns:
        screening_id: str
    """
    db = _get_db()
    now = datetime.utcnow()

    filter_query = {
        "candidate_id": ObjectId(candidate_id),
        "job_id": ObjectId(job_id),
    }

    update_doc = {
        "$set": {
            "resume_id": ObjectId(resume_id),
            "skill_score": scores["skill_score"],
            "experience_score": scores["experience_score"],
            "education_score": scores["education_score"],
            "semantic_similarity_score": scores["semantic_similarity_score"],
            "final_score": scores["final_score"],
            "status": status,
            "evaluation_breakdown": evaluation_breakdown,
            "llm_feedback": llm_feedback,
            "resume_embedding": resume_embedding,
            "jd_embedding": jd_embedding,
            "updated_at": now,
        },
        "$setOnInsert": {
            "candidate_id": ObjectId(candidate_id),
            "job_id": ObjectId(job_id),
            "created_at": now,
        }
    }

    result = db.screenings.update_one(filter_query, update_doc, upsert=True)

    if result.upserted_id:
        screening_id = str(result.upserted_id)
        logger.info(f"[store_tool] New screening created: {screening_id}")
    else:
        doc = db.screenings.find_one(filter_query, {"_id": 1})
        screening_id = str(doc["_id"])
        logger.info(f"[store_tool] Existing screening updated: {screening_id}")

    return screening_id


def ensure_indexes():
    """Create required MongoDB indexes. Call once at startup."""
    db = _get_db()
    db.candidates.create_index("email", unique=True)
    db.screenings.create_index(
        [("candidate_id", 1), ("job_id", 1)], unique=True
    )
    db.screenings.create_index([("final_score", -1)])
    db.screenings.create_index("status")
    logger.info("[store_tool] MongoDB indexes ensured.")
