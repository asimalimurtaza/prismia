from databases.mongo_db import db
from datetime import datetime
from bson import ObjectId

onboarding_col = db["onboarding_records"]

def create_onboarding_record(employee: dict) -> str:
    from bson import ObjectId
    candidate_id = employee["candidate_id"]
    if isinstance(candidate_id, str):
        candidate_id = ObjectId(candidate_id)

    existing = onboarding_col.find_one({"candidate_id": candidate_id})
    if existing:
        return str(existing["_id"])

    record = {
        "candidate_id": candidate_id,
        "full_name": employee["full_name"],
        "email": employee["email"],
        "job_role": employee["job_role"],
        "onboarding_status": "pending",
        "documents_collected": [],
        "documents_collected_at": None,
        "documents_submitted_by_candidate": False, 
        "access_list": [],
        "access_setup_at": None,
        "equipment_list": [],
        "equipment_assigned_at": None,
        "training_plan": [],
        "training_scheduled_at": None,
        "initial_tasks": [],
        "tasks_assigned_at": None,
        "welcome_sent_at": None,
        "created_at": datetime.utcnow(),
        "completed_at": None,
    }
    result = onboarding_col.insert_one(record)
    return str(result.inserted_id)

def update_onboarding_record(candidate_id, fields: dict):
    if isinstance(candidate_id, str):
        candidate_id = ObjectId(candidate_id)
    onboarding_col.update_one(
        {"candidate_id": candidate_id},
        {"$set": fields}
    )


def get_onboarding_record(candidate_id) -> dict | None:
    if isinstance(candidate_id, str):
        candidate_id = ObjectId(candidate_id)
    return onboarding_col.find_one({"candidate_id": candidate_id})