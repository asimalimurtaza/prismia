from databases.mongo_db import db

interview_feedback_col = db["interview_feedback"]


def get_hired_candidates(job_role: str = None) -> list:
    pipeline = [
        {"$match": {"decision": "hired"}},
        {
            "$lookup": {
                "from": "interviews",
                "localField": "interview_id",
                "foreignField": "_id",
                "as": "interview",
            }
        },
        {"$unwind": "$interview"},
        {
            "$lookup": {
                "from": "candidates",
                "localField": "candidate_id",
                "foreignField": "_id",
                "as": "candidate",
            }
        },
        {"$unwind": "$candidate"},
        {
            "$project": {
                "_id": 0,
                "candidate_id": {"$toString": "$candidate._id"},  # ← convert here
                "full_name": {
                    "$concat": ["$candidate.first_name", " ", "$candidate.last_name"]
                },
                "email": "$candidate.email",
                "job_role": "$interview.job_title",
                "decision": 1,
                "technical_score": 1,
                "communication_score": 1,
                "cultural_fit_score": 1,
            }
        },
    ]
    if job_role:
        pipeline.append({"$match": {"job_role": job_role}})
    return list(interview_feedback_col.aggregate(pipeline))


def get_rejected_candidates(job_role: str = None) -> list:
    pipeline = [
        {"$match": {"decision": "rejected"}},
        {
            "$lookup": {
                "from": "interviews",
                "localField": "interview_id",
                "foreignField": "_id",
                "as": "interview",
            }
        },
        {"$unwind": "$interview"},
        {
            "$lookup": {
                "from": "candidates",
                "localField": "candidate_id",
                "foreignField": "_id",
                "as": "candidate",
            }
        },
        {"$unwind": "$candidate"},
        {
            "$project": {
                "_id": 0,
                "candidate_id": {"$toString": "$candidate._id"},  # ← convert here
                "full_name": {
                    "$concat": ["$candidate.first_name", " ", "$candidate.last_name"]
                },
                "email": "$candidate.email",
                "job_role": "$interview.job_title",
                "decision": 1,
            }
        },
    ]
    if job_role:
        pipeline.append({"$match": {"job_role": job_role}})
    return list(interview_feedback_col.aggregate(pipeline))


def get_candidate_by_id(candidate_id) -> dict | None:
    from bson import ObjectId
    if isinstance(candidate_id, str):
        candidate_id = ObjectId(candidate_id)

    pipeline = [
        {"$match": {"candidate_id": candidate_id, "decision": "hired"}},
        {
            "$lookup": {
                "from": "interviews",
                "localField": "interview_id",
                "foreignField": "_id",
                "as": "interview",
            }
        },
        {"$unwind": "$interview"},
        {
            "$lookup": {
                "from": "candidates",
                "localField": "candidate_id",
                "foreignField": "_id",
                "as": "candidate",
            }
        },
        {"$unwind": "$candidate"},
        {
            "$project": {
                "_id": 0,
                "candidate_id": {"$toString": "$candidate._id"},  # ← convert here
                "full_name": {
                    "$concat": ["$candidate.first_name", " ", "$candidate.last_name"]
                },
                "email": "$candidate.email",
                "job_role": "$interview.job_title",
                "decision": 1,
            }
        },
    ]
    results = list(interview_feedback_col.aggregate(pipeline))
    return results[0] if results else None