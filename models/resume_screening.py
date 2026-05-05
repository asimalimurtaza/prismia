"""
MongoDB Schema Definitions for Resume Screening Module
"""

from datetime import datetime
from typing import Optional


# ─────────────────────────────────────────────
# candidates collection
# ─────────────────────────────────────────────
CANDIDATE_SCHEMA = {
    "_id": "ObjectId",
    "email": "string (unique index)",
    "full_name": "string",
    "phone": "string | null",
    "created_at": "datetime",
    "updated_at": "datetime",
    "source": "gmail | forms | upload",
}

# ─────────────────────────────────────────────
# resumes collection
# ─────────────────────────────────────────────
RESUME_SCHEMA = {
    "_id": "ObjectId",
    "candidate_id": "ObjectId (ref: candidates)",
    "raw_text": "string",
    "file_name": "string",
    "file_source": "gmail | forms | upload",
    "parsed_data": {
        "skills": ["list of strings"],
        "total_experience_years": "float",
        "education": "string",
    },
    "resume_embedding": ["list of floats (optional)"],
    "created_at": "datetime",
}

# ─────────────────────────────────────────────
# jobs collection
# ─────────────────────────────────────────────
JOB_SCHEMA = {
    "_id": "ObjectId",
    "jd_id":"string (unique)",
    "title": "string",
    "description": "string",
    "required_skills": ["list of strings"],
    "min_experience_years": "float",
    "education_requirement": "string",  # e.g. "Bachelor's", "Master's"
    "jd_embedding": ["list of floats (optional)"],
    "created_at": "datetime",
    "is_active": "bool",
}

# ─────────────────────────────────────────────
# screenings collection
# ─────────────────────────────────────────────
SCREENING_SCHEMA = {
    "_id": "ObjectId",
    "candidate_id": "ObjectId (ref: candidates)",
    "job_id": "ObjectId (ref: jobs)",
    "resume_id": "ObjectId (ref: resumes)",
    "skill_score": "float (0-100)",
    "experience_score": "float (0-100)",
    "education_score": "float (0-100)",
    "semantic_similarity_score": "float (0-100)",
    "final_score": "float (0-100)",
    "status": "shortlisted | rejected",
    "evaluation_breakdown": {
        "matched_skills": ["list of strings"],
        "missing_skills": ["list of strings"],
        "experience_gap": "float",
        "education_match": "bool",
    },
    "llm_feedback": "string",
    "resume_embedding": ["list of floats (optional)"],
    "jd_embedding": ["list of floats (optional)"],
    "created_at": "datetime",
}


def get_mongo_indexes():
    """Return index definitions for each collection."""
    return {
        "candidates": [
            {"keys": [("email", 1)], "options": {"unique": True}},
        ],
        "resumes": [
            {"keys": [("candidate_id", 1)], "options": {}},
        ],
        "jobs": [
            {"keys": [("is_active", 1)], "options": {}},
        ],
        "screenings": [
            # Unique per candidate + job to prevent duplicate screenings
            {"keys": [("candidate_id", 1), ("job_id", 1)], "options": {"unique": True}},
            {"keys": [("status", 1)], "options": {}},
            {"keys": [("final_score", -1)], "options": {}},
        ],
    }


def candidate_doc(email: str, full_name: str, phone: Optional[str], source: str) -> dict:
    now = datetime.utcnow()
    return {
        "email": email.lower().strip(),
        "full_name": full_name,
        "phone": phone,
        "source": source,
        "created_at": now,
        "updated_at": now,
    }


def resume_doc(candidate_id, raw_text: str, file_name: str, file_source: str,
               parsed_data: dict, embedding: Optional[list] = None) -> dict:
    return {
        "candidate_id": candidate_id,
        "raw_text": raw_text,
        "file_name": file_name,
        "file_source": file_source,
        "parsed_data": parsed_data,
        "resume_embedding": embedding,
        "created_at": datetime.utcnow(),
    }


def screening_doc(candidate_id, job_id, resume_id,
                  scores: dict, status: str, breakdown: dict,
                  llm_feedback: str,
                  resume_embedding: Optional[list] = None,
                  jd_embedding: Optional[list] = None) -> dict:
    return {
        "candidate_id": candidate_id,
        "job_id": job_id,
        "resume_id": resume_id,
        "skill_score": scores["skill_score"],
        "experience_score": scores["experience_score"],
        "education_score": scores["education_score"],
        "semantic_similarity_score": scores["semantic_similarity_score"],
        "final_score": scores["final_score"],
        "status": status,
        "evaluation_breakdown": breakdown,
        "llm_feedback": llm_feedback,
        "resume_embedding": resume_embedding,
        "jd_embedding": jd_embedding,
        "created_at": datetime.utcnow(),
    }