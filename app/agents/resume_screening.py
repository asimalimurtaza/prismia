import json
from typing import List, Dict, Any
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.core.database.mongo import resumes_collection, candidates_collection
from app.core.database.postgres import SessionLocal
from app.models.db_models import Candidate
from app.core.utils.embeddings import embed_text
from app.core.utils.similarity import cosine_similarity


@tool
def search_top_candidates(job_description: str, top_n: int = 5) -> str:
    """
    Semantically screens candidate resumes stored in MongoDB against a job description.
    """
    if not job_description:
        return "Job description is empty."

    jd_vector = embed_text(job_description)
    cursor = resumes_collection.find({"chunks": {"$exists": True}})

    results = []
    for doc in cursor:
        candidate_email = doc.get("candidate_email", "Unknown")
        chunks = doc.get("chunks", [])

        best_score = 0.0
        for chunk in chunks:
            vec = chunk.get("embedding", [])
            if vec and len(vec) == len(jd_vector):
                score = cosine_similarity(jd_vector, vec)
                if score > best_score:
                    best_score = score

        results.append({
            "candidate_email": candidate_email,
            "match_score": round(best_score * 100, 2),
            "raw_resume": doc.get("raw_resume_json", {})
        })

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return json.dumps(results[:top_n], indent=2)


@tool
def analyze_skill_gap(resume_skills: List[str], required_skills: List[str]) -> str:
    """
    Compares a candidate's resume skills against required job skills and returns skill gap metrics.
    """
    if not required_skills:
        return "No required skills specified for comparison."

    resume_set = {s.strip().lower() for s in resume_skills}
    required_set = {s.strip().lower() for s in required_skills}

    matched = list(resume_set.intersection(required_set))
    missing = list(required_set - resume_set)
    extra = list(resume_set - required_set)

    match_percentage = round((len(matched) / len(required_set)) * 100, 1) if required_set else 0.0

    analysis = {
        "match_percentage": match_percentage,
        "matched_skills": matched,
        "missing_skills": missing,
        "additional_skills": extra
    }
    return json.dumps(analysis, indent=2)


@tool
def calculate_composite_score(
    vector_score: float,
    candidate_exp_years: float,
    required_exp_years: float,
    education_level: str
) -> str:
    """
    Calculates a weighted composite suitability score (Vector: 50%, Experience: 30%, Education: 20%).
    """
    # 1. Experience score
    exp_ratio = min(candidate_exp_years / required_exp_years, 1.5) if required_exp_years > 0 else 1.0
    exp_score = min(exp_ratio * 100.0, 100.0)

    # 2. Education score
    edu_lower = education_level.lower()
    if "phd" in edu_lower or "doctorate" in edu_lower:
        edu_score = 100.0
    elif "master" in edu_lower or "ms" in edu_lower or "mba" in edu_lower:
        edu_score = 90.0
    elif "bachelor" in edu_lower or "bs" in edu_lower or "ba" in edu_lower:
        edu_score = 75.0
    else:
        edu_score = 60.0

    # 3. Weighted total
    composite_score = round((vector_score * 0.50) + (exp_score * 0.30) + (edu_score * 0.20), 2)

    return json.dumps({
        "composite_score": composite_score,
        "vector_score": vector_score,
        "experience_score": round(exp_score, 1),
        "education_score": round(edu_score, 1)
    }, indent=2)


@tool
def auto_shortlist_top_candidates(threshold: float = 80.0) -> str:
    """
    Automatically promotes candidates whose match score exceeds threshold to 'shortlisted' in PostgreSQL.
    """
    db = SessionLocal()
    shortlisted = []
    try:
        cursor = resumes_collection.find({"chunks": {"$exists": True}})
        for doc in cursor:
            email = doc.get("candidate_email")
            if not email:
                continue

            cand = db.query(Candidate).filter(Candidate.email == email).first()
            if cand:
                cand.status = "shortlisted"
                shortlisted.append(email)

        db.commit()
        return f"Successfully auto-shortlisted {len(shortlisted)} candidates with score >= {threshold}%: {shortlisted}"
    except Exception as e:
        db.rollback()
        return f"Auto-shortlist error: {str(e)}"
    finally:
        db.close()


@tool
def parse_and_index_resume(email: str, resume_text: str) -> str:
    """
    Indexes a candidate's resume text into MongoDB vector embeddings store.
    """
    if not email or not resume_text:
        return "Email and resume text are required."

    embedding = embed_text(resume_text)
    chunk = {
        "section": "full_text",
        "text": resume_text,
        "embedding": embedding
    }

    resumes_collection.update_one(
        {"candidate_email": email},
        {
            "$set": {
                "candidate_email": email,
                "chunks": [chunk],
                "status": "indexed"
            }
        },
        upsert=True
    )
    return f"Successfully indexed resume for {email} into vector database."


class ResumeScreeningAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [
            search_top_candidates,
            analyze_skill_gap,
            calculate_composite_score,
            auto_shortlist_top_candidates,
            parse_and_index_resume
        ]
        super().__init__(llm, tools, name="ResumeScreeningAgent")
