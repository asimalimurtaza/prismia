from datetime import datetime
from bson import ObjectId
from databases.mongo_db import resumes_collection, screenings_collection, jobs_collection, candidates_collection, interviews_collection




def add_candidate(
    full_name: str,
    email: str,
    phone: str,
    source: str = "upload"
):
    candidate = {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "source": source,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    result = candidates_collection.insert_one(candidate)

    return {
        "candidate_id": str(result.inserted_id),
        "message": f"{full_name} added successfully"
    }


def get_candidate(candidate_id: str):
    candidate = candidates_collection.find_one(
        {"_id": ObjectId(candidate_id)},
        {"resume_embedding": 0}
    )

    if not candidate:
        return "Candidate not found"

    candidate["_id"] = str(candidate["_id"])

    return candidate

def list_candidates(limit: int = 20):
    candidates = []

    cursor = candidates_collection.find().limit(limit)

    for c in cursor:
        c["_id"] = str(c["_id"])
        candidates.append(c)

    return candidates

def update_candidate_status(candidate_id: str, status: str):

    result = candidates_collection.update_one(
        {"_id": ObjectId(candidate_id)},
        {
            "$set": {
                "status": status,
                "updated_at": datetime.utcnow()
            }
        }
    )

    if result.modified_count == 0:
        return "No candidate updated"

    return f"Candidate status updated to {status}"



def create_job(
    jd_id: str,
    title: str,
    description: str,
    required_skills: list,
    min_experience_years: int,
    education_requirement: str,
    jd_embedding: list
):

    job = {
        "jd_id": jd_id,
        "title": title,
        "description": description,
        "required_skills": required_skills,
        "min_experience_years": min_experience_years,
        "education_requirement": education_requirement,
        "jd_embedding": jd_embedding,
        "is_active": True,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    result = jobs_collection.insert_one(job)

    return {
        "job_id": str(result.inserted_id),
        "message": "Job created successfully"
    }

def get_active_jobs():

    jobs = []

    cursor = jobs_collection.find(
        {"is_active": True},
        {"jd_embedding": 0}
    )

    for job in cursor:
        job["_id"] = str(job["_id"])
        jobs.append(job)

    return jobs


def store_resume(
    candidate_id: str,
    raw_text: str,
    file_name: str,
    parsed_data: dict,
    resume_embedding: list,
    file_source: str = "upload"
):

    resume = {
        "candidate_id": ObjectId(candidate_id),
        "raw_text": raw_text,
        "file_name": file_name,
        "file_source": file_source,
        "parsed_data": parsed_data,
        "resume_embedding": resume_embedding,
        "created_at": datetime.utcnow()
    }

    result = resumes_collection.insert_one(resume)

    return {
        "resume_id": str(result.inserted_id),
        "message": "Resume stored successfully"
    }

def get_candidate_resume(candidate_id: str):

    resume = resumes_collection.find_one({
        "candidate_id": ObjectId(candidate_id)
    })

    if not resume:
        return "Resume not found"

    resume["_id"] = str(resume["_id"])

    return resume

def get_top_candidates(job_id: str, limit: int = 5):

    screenings = []

    cursor = screenings_collection.find(
        {
            "job_id": ObjectId(job_id),
            "status": "shortlisted"
        },
        {
            "resume_embedding": 0,
            "jd_embedding": 0
        }
    ).sort("final_score", -1).limit(limit)

    for s in cursor:
        s["_id"] = str(s["_id"])
        screenings.append(s)

    return screenings

def search_candidates_by_skill(skill: str):

    return list(
        resumes_collection.find({
            "parsed_data.skills": {
                "$regex": skill,
                "$options": "i"
            }
        })
    )

def get_candidate_screening_history(candidate_id: str):

    screenings = list(
        screenings_collection.find({
            "candidate_id": ObjectId(candidate_id)
        })
    )

    return screenings

def get_upcoming_interviews():

    return list(
        interviews_collection.find({
            "status": "scheduled"
        }).sort("scheduled_at", 1)
    )