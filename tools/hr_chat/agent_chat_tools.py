from langchain_core.tools import tool
from bson import ObjectId
from datetime import datetime, timedelta

from databases.mongo_db import (
    candidates_collection,
    screenings_collection,
    interviews_collection,
    resumes_collection,
    jobs_collection
)


# =========================================================
# CANDIDATE TOOLS
# =========================================================

@tool
def fetch_candidate_details(candidate_name: str) -> str:
    """
    Fetch candidate details using full or partial name.
    """

    candidate = candidates_collection.find_one({
        "full_name": {
            "$regex": candidate_name,
            "$options": "i"
        }
    })

    if not candidate:
        return "Candidate not found."

    return (
        f"Candidate Details:\n"
        f"Name: {candidate.get('full_name')}\n"
        f"Email: {candidate.get('email')}\n"
        f"Phone: {candidate.get('phone')}\n"
        f"Source: {candidate.get('source')}"
    )


@tool
def add_candidate_agent(
    full_name: str,
    email: str,
    phone: str,
    source: str = "chat_agent"
) -> str:
    """
    Adds a new candidate to MongoDB.
    """

    existing = candidates_collection.find_one({"email": email})

    if existing:
        return "Candidate already exists."

    candidate = {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "source": source,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    result = candidates_collection.insert_one(candidate)

    return (
        f"Candidate added successfully.\n"
        f"Candidate ID: {str(result.inserted_id)}"
    )


@tool
def update_candidate(
    email: str,
    full_name: str = None,
    phone: str = None,
    source: str = None
) -> str:
    """
    Updates candidate details using email.
    """

    candidate = candidates_collection.find_one({"email": email})

    if not candidate:
        return "Candidate not found."

    update_data = {
        "updated_at": datetime.utcnow()
    }

    if full_name:
        update_data["full_name"] = full_name

    if phone:
        update_data["phone"] = phone

    if source:
        update_data["source"] = source

    candidates_collection.update_one(
        {"email": email},
        {"$set": update_data}
    )

    return "Candidate updated successfully."


@tool
def delete_candidate(candidate_email: str) -> str:
    """
    Deletes candidate using email.
    """

    result = candidates_collection.delete_one({
        "email": candidate_email
    })

    if result.deleted_count == 0:
        return "Candidate not found."

    return f"Candidate {candidate_email} deleted successfully."


@tool
def list_candidates(limit: int = 20, offset: int = 0) -> list:
    """
    Returns paginated list of candidates.
    """

    candidates = []

    cursor = (
        candidates_collection
        .find()
        .skip(offset)
        .limit(limit)
    )

    for c in cursor:
        candidates.append({
            "id": str(c["_id"]),
            "full_name": c.get("full_name"),
            "email": c.get("email"),
            "phone": c.get("phone"),
            "source": c.get("source")
        })

    return candidates


@tool
def search_candidates_by_source(source: str) -> list:
    """
    Returns candidates filtered by source.
    """

    candidates = candidates_collection.find({
        "source": {
            "$regex": source,
            "$options": "i"
        }
    })

    results = []

    for c in candidates:
        results.append({
            "id": str(c["_id"]),
            "full_name": c.get("full_name"),
            "email": c.get("email"),
            "source": c.get("source")
        })

    return results


@tool
def candidate_exists(email: str) -> bool:
    """
    Checks whether candidate exists.
    """

    candidate = candidates_collection.find_one({
        "email": email
    })

    return candidate is not None


@tool
def count_candidates() -> int:
    """
    Returns total candidate count.
    """

    return candidates_collection.count_documents({})


# =========================================================
# RESUME TOOLS
# =========================================================

@tool
def get_candidate_resume(candidate_id: str) -> dict:
    """
    Fetch candidate resume.
    """

    resume = resumes_collection.find_one({
        "candidate_id": ObjectId(candidate_id)
    })

    if not resume:
        return {"message": "Resume not found"}

    resume["_id"] = str(resume["_id"])
    resume["candidate_id"] = str(resume["candidate_id"])

    resume.pop("resume_embedding", None)

    return resume


@tool
def search_candidates_by_skill(skill: str) -> list:
    """
    Search resumes by skill.
    """

    cursor = resumes_collection.find({
        "parsed_data.skills": {
            "$regex": skill,
            "$options": "i"
        }
    })

    results = []

    for r in cursor:
        results.append({
            "resume_id": str(r["_id"]),
            "candidate_id": str(r["candidate_id"]),
            "file_name": r.get("file_name")
        })

    return results


# =========================================================
# JOB TOOLS
# =========================================================

@tool
def list_active_jobs() -> list:
    """
    Returns active job descriptions.
    """

    jobs = []

    cursor = jobs_collection.find(
        {"is_active": True},
        {"jd_embedding": 0}
    )

    for job in cursor:
        jobs.append({
            "id": str(job["_id"]),
            "jd_id": job.get("jd_id"),
            "title": job.get("title"),
            "required_skills": job.get("required_skills"),
            "min_experience_years": job.get("min_experience_years")
        })

    return jobs


@tool
def get_job_details(job_id: str) -> dict:
    """
    Fetch job details.
    """

    job = jobs_collection.find_one({
        "_id": ObjectId(job_id)
    })

    if not job:
        return {"message": "Job not found"}

    job["_id"] = str(job["_id"])

    job.pop("jd_embedding", None)

    return job


# =========================================================
# SCREENING TOOLS
# =========================================================

@tool
def get_top_candidates_for_job(
    job_id: str,
    limit: int = 5
) -> list:
    """
    Returns top screened candidates.
    """

    screenings = []

    cursor = (
        screenings_collection
        .find(
            {"job_id": ObjectId(job_id)},
            {
                "resume_embedding": 0,
                "jd_embedding": 0
            }
        )
        .sort("final_score", -1)
        .limit(limit)
    )

    for s in cursor:
        screenings.append({
            "screening_id": str(s["_id"]),
            "candidate_id": str(s["candidate_id"]),
            "final_score": s.get("final_score"),
            "status": s.get("status"),
            "semantic_similarity_score": s.get("semantic_similarity_score")
        })

    return screenings


@tool
def get_candidate_screening_history(candidate_id: str) -> list:
    """
    Returns screening history for candidate.
    """

    cursor = screenings_collection.find(
        {"candidate_id": ObjectId(candidate_id)},
        {
            "resume_embedding": 0,
            "jd_embedding": 0
        }
    )

    results = []

    for s in cursor:
        results.append({
            "screening_id": str(s["_id"]),
            "job_id": str(s["job_id"]),
            "final_score": s.get("final_score"),
            "status": s.get("status"),
            "created_at": str(s.get("created_at"))
        })

    return results


# =========================================================
# INTERVIEW TOOLS
# =========================================================

@tool
def get_upcoming_interviews() -> list:
    """
    Returns scheduled interviews.
    """

    cursor = (
        interviews_collection
        .find({"status": "scheduled"})
        .sort("scheduled_at", 1)
    )

    interviews = []

    for i in cursor:
        interviews.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at")),
            "meet_link": i.get("meet_link"),
            "interviewer_email": i.get("interviewer_email")
        })

    return interviews


@tool
def update_interview_status(
    interview_id: str,
    status: str
) -> str:
    """
    Updates interview status.
    """

    result = interviews_collection.update_one(
        {"_id": ObjectId(interview_id)},
        {
            "$set": {
                "status": status,
                "updated_at": datetime.utcnow()
            }
        }
    )

    if result.modified_count == 0:
        return "Interview not found."

    return f"Interview updated to {status}"

# =========================================================
# CANDIDATE ANALYTICS TOOLS
# =========================================================

@tool
def get_recent_candidates(days: int = 7) -> list:
    """
    Returns candidates added in recent days.
    """

    cutoff = datetime.utcnow() - timedelta(days=days)

    cursor = candidates_collection.find({
        "created_at": {"$gte": cutoff}
    }).sort("created_at", -1)

    results = []

    for c in cursor:
        results.append({
            "candidate_id": str(c["_id"]),
            "full_name": c.get("full_name"),
            "email": c.get("email"),
            "source": c.get("source"),
            "created_at": str(c.get("created_at"))
        })

    return results


@tool
def get_candidates_by_source(source: str) -> list:
    """
    Fetch candidates by source such as upload/chat_agent/referral.
    """

    cursor = candidates_collection.find({
        "source": {
            "$regex": source,
            "$options": "i"
        }
    })

    results = []

    for c in cursor:
        results.append({
            "candidate_id": str(c["_id"]),
            "full_name": c.get("full_name"),
            "email": c.get("email")
        })

    return results


@tool
def get_candidate_by_email(email: str) -> dict:
    """
    Fetch candidate using email.
    """

    candidate = candidates_collection.find_one({
        "email": email
    })

    if not candidate:
        return {"message": "Candidate not found"}

    return {
        "candidate_id": str(candidate["_id"]),
        "full_name": candidate.get("full_name"),
        "email": candidate.get("email"),
        "phone": candidate.get("phone"),
        "source": candidate.get("source")
    }


# =========================================================
# RESUME FETCHING TOOLS
# =========================================================

@tool
def get_resume_parsed_data(candidate_id: str) -> dict:
    """
    Returns parsed resume data for candidate.
    """

    resume = resumes_collection.find_one({
        "candidate_id": ObjectId(candidate_id)
    })

    if not resume:
        return {"message": "Resume not found"}

    return resume.get("parsed_data", {})


@tool
def get_resume_text(candidate_id: str) -> str:
    """
    Returns raw resume text.
    """

    resume = resumes_collection.find_one({
        "candidate_id": ObjectId(candidate_id)
    })

    if not resume:
        return "Resume not found"

    return resume.get("raw_text", "")


@tool
def list_uploaded_resumes(limit: int = 20) -> list:
    """
    Returns recently uploaded resumes.
    """

    cursor = (
        resumes_collection
        .find({}, {"resume_embedding": 0})
        .sort("created_at", -1)
        .limit(limit)
    )

    results = []

    for r in cursor:
        results.append({
            "resume_id": str(r["_id"]),
            "candidate_id": str(r["candidate_id"]),
            "file_name": r.get("file_name"),
            "file_source": r.get("file_source"),
            "created_at": str(r.get("created_at"))
        })

    return results


@tool
def get_resume_by_file_name(file_name: str) -> dict:
    """
    Fetch resume by uploaded file name.
    """

    resume = resumes_collection.find_one({
        "file_name": {
            "$regex": file_name,
            "$options": "i"
        }
    })

    if not resume:
        return {"message": "Resume not found"}

    return {
        "resume_id": str(resume["_id"]),
        "candidate_id": str(resume["candidate_id"]),
        "file_name": resume.get("file_name"),
        "created_at": str(resume.get("created_at"))
    }


# =========================================================
# JOB FETCHING TOOLS
# =========================================================

@tool
def search_jobs_by_skill(skill: str) -> list:
    """
    Returns jobs requiring a specific skill.
    """

    cursor = jobs_collection.find({
        "required_skills": {
            "$regex": skill,
            "$options": "i"
        }
    })

    results = []

    for job in cursor:
        results.append({
            "job_id": str(job["_id"]),
            "jd_id": job.get("jd_id"),
            "title": job.get("title"),
            "required_skills": job.get("required_skills")
        })

    return results


@tool
def get_job_by_jd_id(jd_id: str) -> dict:
    """
    Fetch job using JD ID.
    """

    job = jobs_collection.find_one({
        "jd_id": jd_id
    })

    if not job:
        return {"message": "Job not found"}

    return {
        "job_id": str(job["_id"]),
        "title": job.get("title"),
        "description": job.get("description"),
        "required_skills": job.get("required_skills"),
        "min_experience_years": job.get("min_experience_years")
    }


@tool
def get_jobs_by_experience(min_years: int) -> list:
    """
    Returns jobs requiring minimum experience.
    """

    cursor = jobs_collection.find({
        "min_experience_years": {
            "$gte": min_years
        }
    })

    results = []

    for job in cursor:
        results.append({
            "job_id": str(job["_id"]),
            "title": job.get("title"),
            "min_experience_years": job.get("min_experience_years")
        })

    return results


# =========================================================
# SCREENING FETCHING TOOLS
# =========================================================

@tool
def get_screening_details(screening_id: str) -> dict:
    """
    Returns complete screening details.
    """

    screening = screenings_collection.find_one({
        "_id": ObjectId(screening_id)
    })

    if not screening:
        return {"message": "Screening not found"}

    screening["_id"] = str(screening["_id"])

    screening.pop("resume_embedding", None)
    screening.pop("jd_embedding", None)

    return screening


@tool
def get_shortlisted_candidates(job_id: str) -> list:
    """
    Returns shortlisted candidates for a job.
    """

    cursor = screenings_collection.find({
        "job_id": ObjectId(job_id),
        "status": "shortlisted"
    }).sort("final_score", -1)

    results = []

    for s in cursor:
        results.append({
            "candidate_id": str(s["candidate_id"]),
            "screening_id": str(s["_id"]),
            "final_score": s.get("final_score"),
            "skill_score": s.get("skill_score")
        })

    return results


@tool
def get_rejected_candidates(job_id: str) -> list:
    """
    Returns rejected candidates for a job.
    """

    cursor = screenings_collection.find({
        "job_id": ObjectId(job_id),
        "status": "rejected"
    })

    results = []

    for s in cursor:
        results.append({
            "candidate_id": str(s["candidate_id"]),
            "screening_id": str(s["_id"]),
            "final_score": s.get("final_score")
        })

    return results


@tool
def get_screening_feedback(candidate_id: str) -> list:
    """
    Returns LLM screening feedback for candidate.
    """

    cursor = screenings_collection.find({
        "candidate_id": ObjectId(candidate_id)
    })

    results = []

    for s in cursor:
        results.append({
            "job_id": str(s["job_id"]),
            "final_score": s.get("final_score"),
            "feedback": s.get("llm_feedback")
        })

    return results


@tool
def get_best_matching_candidate(job_id: str) -> dict:
    """
    Returns highest scoring candidate for job.
    """

    screening = screenings_collection.find_one(
        {
            "job_id": ObjectId(job_id)
        },
        sort=[("final_score", -1)]
    )

    if not screening:
        return {"message": "No candidates found"}

    return {
        "candidate_id": str(screening["candidate_id"]),
        "screening_id": str(screening["_id"]),
        "final_score": screening.get("final_score"),
        "status": screening.get("status")
    }


# =========================================================
# INTERVIEW FETCHING TOOLS
# =========================================================

@tool
def get_interview_details(interview_id: str) -> dict:
    """
    Returns interview details.
    """

    interview = interviews_collection.find_one({
        "_id": ObjectId(interview_id)
    })

    if not interview:
        return {"message": "Interview not found"}

    interview["_id"] = str(interview["_id"])

    return interview


@tool
def get_candidate_interviews(candidate_id: str) -> list:
    """
    Returns interviews of candidate.
    """

    cursor = interviews_collection.find({
        "candidate_id": ObjectId(candidate_id)
    }).sort("scheduled_at", -1)

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at")),
            "status": i.get("status")
        })

    return results


@tool
def get_interviews_by_status(status: str) -> list:
    """
    Returns interviews filtered by status.
    """

    cursor = interviews_collection.find({
        "status": {
            "$regex": status,
            "$options": "i"
        }
    })

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at"))
        })

    return results


@tool
def get_pending_email_interviews() -> list:
    """
    Returns interviews whose emails are not sent yet.
    """

    cursor = interviews_collection.find({
        "email_sent": False
    })

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at"))
        })

    return results


@tool
def get_interviewer_schedule(interviewer_email: str) -> list:
    """
    Returns interviews assigned to interviewer.
    """

    cursor = interviews_collection.find({
        "interviewer_email": interviewer_email
    }).sort("scheduled_at", 1)

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at")),
            "status": i.get("status")
        })

    return results

@tool
def get_top_skills_from_resumes(limit: int = 10) -> list:
    """
    Returns most common skills from resumes.
    """

    pipeline = [
        {"$unwind": "$parsed_data.skills"},
        {
            "$group": {
                "_id": "$parsed_data.skills",
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"count": -1}},
        {"$limit": limit}
    ]

    results = resumes_collection.aggregate(pipeline)

    return [
        {
            "skill": r["_id"],
            "count": r["count"]
        }
        for r in results
    ]

@tool
def get_todays_interviews() -> list:
    """
    Returns interviews scheduled today.
    """

    today = datetime.utcnow().date()

    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())

    cursor = interviews_collection.find({
        "scheduled_at": {
            "$gte": start,
            "$lte": end
        }
    }).sort("scheduled_at", 1)

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at")),
            "meet_link": i.get("meet_link")
        })

    return results


@tool
def get_overdue_interviews() -> list:
    """
    Returns interviews whose scheduled time passed
    but status is still scheduled.
    """

    now = datetime.utcnow()

    cursor = interviews_collection.find({
        "scheduled_at": {"$lt": now},
        "status": "scheduled"
    })

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "job_title": i.get("job_title"),
            "scheduled_at": str(i.get("scheduled_at"))
        })

    return results


@tool
def get_interviews_needing_email() -> list:
    """
    Returns interviews where email sending failed/pending.
    """

    cursor = interviews_collection.find({
        "$or": [
            {"email_sent": False},
            {"email_sent": {"$exists": False}}
        ]
    })

    results = []

    for i in cursor:
        results.append({
            "interview_id": str(i["_id"]),
            "candidate_id": str(i["candidate_id"]),
            "interviewer_email": i.get("interviewer_email"),
            "scheduled_at": str(i.get("scheduled_at"))
        })

    return results


# =========================================================
# JOB ANALYTICS TOOLS
# =========================================================

@tool
def get_jobs_without_candidates() -> list:
    """
    Returns jobs with no screening results.
    """

    jobs = jobs_collection.find({
        "is_active": True
    })

    results = []

    for job in jobs:

        screening_exists = screenings_collection.find_one({
            "job_id": job["_id"]
        })

        if not screening_exists:
            results.append({
                "job_id": str(job["_id"]),
                "title": job.get("title"),
                "jd_id": job.get("jd_id")
            })

    return results


@tool
def get_most_applied_jobs(limit: int = 5) -> list:
    """
    Returns jobs with highest screening count.
    """

    pipeline = [
        {
            "$group": {
                "_id": "$job_id",
                "applications": {"$sum": 1}
            }
        },
        {"$sort": {"applications": -1}},
        {"$limit": limit}
    ]

    results = screenings_collection.aggregate(pipeline)

    final = []

    for r in results:

        job = jobs_collection.find_one({
            "_id": r["_id"]
        })

        final.append({
            "job_id": str(r["_id"]),
            "job_title": job.get("title") if job else None,
            "applications": r["applications"]
        })

    return final


# =========================================================
# AGENT DECISION SUPPORT TOOLS
# =========================================================

@tool
def get_best_candidate_for_interview(job_id: str) -> dict:
    """
    Returns highest scoring candidate
    who has not been interviewed yet.
    """

    screenings = screenings_collection.find({
        "job_id": ObjectId(job_id),
        "status": "shortlisted"
    }).sort("final_score", -1)

    for s in screenings:

        interview_exists = interviews_collection.find_one({
            "candidate_id": s["candidate_id"],
            "job_id": ObjectId(job_id)
        })

        if not interview_exists:

            candidate = candidates_collection.find_one({
                "_id": s["candidate_id"]
            })

            return {
                "candidate_id": str(s["candidate_id"]),
                "full_name": candidate.get("full_name") if candidate else None,
                "final_score": s.get("final_score")
            }

    return {
        "message": "No candidate available"
    }


@tool
def get_failed_screenings(limit: int = 20) -> list:
    """
    Returns candidates with very low scores.
    Useful for analytics/debugging.
    """

    cursor = screenings_collection.find({
        "final_score": {"$lt": 40}
    }).sort("final_score", 1).limit(limit)

    results = []

    for s in cursor:
        results.append({
            "candidate_id": str(s["candidate_id"]),
            "job_id": str(s["job_id"]),
            "final_score": s.get("final_score"),
            "feedback": s.get("llm_feedback")
        })

    return results