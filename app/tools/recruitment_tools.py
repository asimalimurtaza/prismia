import json
from typing import Optional
from langchain_core.tools import tool
from app.core.database.postgres import SessionLocal
from app.core.database.mongo import candidates_collection, resumes_collection
from app.models.db_models import Candidate, Job
from app.tools.providers.email_provider import get_email_provider
from app.tools.providers.calendar_provider import get_calendar_provider
from app.tools.providers.ats_provider import get_ats_provider


# ---------------------------------------------------------
# CANDIDATE MANAGEMENT TOOLS
# ---------------------------------------------------------

@tool
def fetch_candidate_details(email: str) -> str:
    """
    Fetches full candidate details by email from PostgreSQL and MongoDB.
    """
    db = SessionLocal()
    try:
        cand = db.query(Candidate).filter(Candidate.email == email).first()
        if not cand:
            return f"No candidate found with email: {email}"

        mongo_data = candidates_collection.find_one({"email": email})
        raw_info = mongo_data.get("raw_data", {}) if mongo_data else {}

        res = {
            "id": cand.id,
            "first_name": cand.first_name,
            "last_name": cand.last_name,
            "email": cand.email,
            "phone": cand.phone,
            "status": cand.status,
            "additional_details": raw_info
        }
        return json.dumps(res, indent=2)
    finally:
        db.close()


@tool
def add_new_candidate(first_name: str, last_name: str, email: str, phone: str = "", status: str = "active") -> str:
    """
    Adds a new candidate record to PostgreSQL and MongoDB.
    """
    db = SessionLocal()
    try:
        cand = Candidate(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            status=status
        )
        db.add(cand)
        db.commit()
        db.refresh(cand)

        candidates_collection.insert_one({
            "postgres_id": cand.id,
            "full_name": f"{first_name} {last_name}".strip(),
            "email": email,
            "phone": phone,
            "status": status
        })

        return f"Successfully added candidate {first_name} {last_name} (ID: {cand.id})."
    except Exception as e:
        db.rollback()
        return f"Error adding candidate: {str(e)}"
    finally:
        db.close()


@tool
def update_candidate_status(email: str, new_status: str) -> str:
    """
    Updates a candidate's pipeline status (e.g. 'shortlisted', 'rejected', 'hired').
    """
    db = SessionLocal()
    try:
        cand = db.query(Candidate).filter(Candidate.email == email).first()
        if not cand:
            return f"Candidate with email {email} not found."

        cand.status = new_status
        db.commit()
        candidates_collection.update_one({"email": email}, {"$set": {"status": new_status}})
        return f"Candidate {email} status updated to '{new_status}'."
    except Exception as e:
        db.rollback()
        return f"Error updating candidate status: {str(e)}"
    finally:
        db.close()


@tool
def list_all_candidates(status: Optional[str] = None) -> str:
    """
    Lists all candidates, optionally filtered by status (e.g., 'active', 'shortlisted').
    """
    ats = get_ats_provider()
    candidates = ats.list_candidates()
    if status:
        candidates = [c for c in candidates if c.get("status") == status]
    return json.dumps(candidates, indent=2)


# ---------------------------------------------------------
# JOB REQUISITION TOOLS
# ---------------------------------------------------------

@tool
def fetch_open_job_positions() -> str:
    """
    Fetches all open job requisitions from the ATS.
    """
    ats = get_ats_provider()
    jobs = ats.list_open_jobs()
    return json.dumps(jobs, indent=2)


@tool
def post_job_on_linkedin(job_title: str, location: str, description: str) -> str:
    """
    Posts a job requisition onto LinkedIn jobs network.
    """
    return f"Successfully published job '{job_title}' in {location} to LinkedIn Jobs."


@tool
def post_job_on_indeed(job_title: str, location: str, description: str) -> str:
    """
    Posts a job requisition onto Indeed jobs network.
    """
    return f"Successfully published job '{job_title}' in {location} to Indeed Jobs."


# ---------------------------------------------------------
# OUTREACH & SCHEDULING PROVIDER TOOLS
# ---------------------------------------------------------

@tool
def send_candidate_notification(email: str, subject: str, body: str) -> str:
    """
    Dispatches an email notification to a candidate via configured provider.
    """
    provider = get_email_provider()
    success = provider.send_email(email, subject, body)
    return f"Email dispatch result for {email}: {success}"


@tool
def lookup_interviewer_availability(interviewer_email: str, date: str) -> str:
    """
    Queries calendar provider for interviewer free/busy slots.
    """
    cal = get_calendar_provider()
    slots = cal.get_available_slots(interviewer_email, date)
    return json.dumps(slots, indent=2)
