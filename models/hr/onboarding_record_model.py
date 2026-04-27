from databases.mongo_db import db
from datetime import datetime

onboarding_col = db["onboarding_records"] 

def create_onboarding_record(employee: dict) -> str:
    existing = onboarding_col.find_one({"employee_id": employee["_id"]})
    if existing:
        return str(existing["_id"])

    record = {
        "employee_id": employee["_id"],
        "full_name": employee["full_name"],
        "department": employee["department"],
        "onboarding_status": "pending",
        "equipment_list": [],
        "access_list": [],
        "welcome_sent_at": None,
        "created_at": datetime.utcnow(),
        "completed_at": None,
    }
    result = onboarding_col.insert_one(record)
    return str(result.inserted_id)

def update_onboarding_record(employee_id: str, fields: dict):
    onboarding_col.update_one(
        {"employee_id": employee_id},
        {"$set": fields}
    )

def get_onboarding_record(employee_id: str) -> dict | None:
    return onboarding_col.find_one({"employee_id": employee_id})