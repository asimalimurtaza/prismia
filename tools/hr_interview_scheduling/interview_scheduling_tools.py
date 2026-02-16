from langchain_core.tools import tool
from models.hr_agent_models import Candidate, Application, ResumeScreening, Job, Interview, User
import smtplib, os
from email.mime.text import MIMEText
from dateparser import parse
from datetime import timedelta
from sqlalchemy.orm import Session
from databases.postgres import get_db
from typing import List, Dict
import uuid


@tool
def fetch_candidates_status(job_title: str) -> List[Dict]:
    """
    Fetch screened candidates with resume scores for a given job title.
    """
    db: Session = next(get_db())

    results = (
        db.query(
            Candidate.id,
            Candidate.first_name,
            Candidate.last_name,
            Candidate.email,
            ResumeScreening.role_fit_score,
            ResumeScreening.skill_match_score,
            Application.id.label("application_id"),
            Job.title
        )
        .join(Application, Application.candidate_id == Candidate.id)
        .join(ResumeScreening, ResumeScreening.candidate_id == Candidate.id)
        .join(Job, Job.id == Application.job_id)
        .filter(Application.status == "screened")
        .filter(Job.title.ilike(f"%{job_title}%"))
        .all()
    )

    return [
        {
            "candidate_id": str(r.id),
            "name": f"{r.first_name} {r.last_name}",
            "email": r.email,
            "role_fit_score": float(r.role_fit_score),
            "skill_match_score": float(r.skill_match_score),
            "application_id": str(r.application_id),
            "job_title": r.title
        }
        for r in results
    ]


@tool
def select_top_candidates(
    candidates: List[Dict],
    min_score: float = 70.0,
    limit: int = 5
) -> List[Dict]:
    """
    Select top N candidates above threshold.
    """
    filtered = [
        c for c in candidates
        if c["role_fit_score"] >= min_score and c["skill_match_score"] >= min_score
    ]

    ranked = sorted(
        filtered,
        key=lambda x: (x["role_fit_score"] + x["skill_match_score"]) / 2,
        reverse=True
    )

    return ranked[:limit]


@tool
def create_interview_meet_link(start_time: str) -> dict:
    """
    Return a mock Google Meet link for testing purposes.
    Converts natural language datetime strings into real datetime objects.
    """
    # parse natural language time
    start_dt = parse(start_time)
    if not start_dt:
        return {"error": f"Invalid time: '{start_time}'. Please provide a valid datetime."}

    end_dt = start_dt + timedelta(minutes=30)

    # mock event object
    return {
        "meet_link": "https://meet.mock/interview123",
        "event_id": "mock_event_123",
        "start_time": start_dt.isoformat(),
        "end_time": end_dt.isoformat()
    }


def is_valid_uuid(val: str) -> bool:
    """Check if a string is a valid UUID."""
    try:
        uuid.UUID(str(val))
        return True
    except ValueError:
        return False



@tool
def schedule_interviews(
        selected_candidates: List[Dict],
        interviewer_id: str,
        scheduled_at: str
) -> str:
    """
    Create interview records in DB with natural language datetime.

    interviewer_id may be:
    - a UUID string (preferred)
    - an email address
    - a full or partial name
    - a role (e.g. 'hr_user') -> only accepted when it resolves to a single user
    """
    db: Session = next(get_db())

    # parse natural language datetime
    dt = parse(scheduled_at)
    if not dt:
        return f"Error: Unable to parse scheduled time '{scheduled_at}'. Please provide a valid datetime."

    # resolve interviewer identifier to a UUID
    resolved_interviewer_id = None

    # If a UUID was provided, validate it and ensure the user exists
    if is_valid_uuid(interviewer_id):
        try:
            resolved_interviewer_id = uuid.UUID(interviewer_id)
        except Exception:
            return f"Error: Provided interviewer_id '{interviewer_id}' is not a valid UUID."

        user = db.query(User).filter(User.id == resolved_interviewer_id).first()
        if not user:
            return f"Error: No user found with id '{interviewer_id}'."
    else:
        # Try matching by email (exact, case-insensitive)
        user = db.query(User).filter(User.email.ilike(interviewer_id)).first()
        if not user:
            # Try matching by name (partial match)
            user = db.query(User).filter(User.name.ilike(f"%{interviewer_id}%")).first()
        if not user:
            # Try matching by role (may return multiple)
            users_by_role = db.query(User).filter(User.role.ilike(f"%{interviewer_id}%")).all()
            if len(users_by_role) == 1:
                user = users_by_role[0]
            elif len(users_by_role) > 1:
                # Ambiguous role -> ask for explicit user
                ids = [str(u.id) for u in users_by_role]
                return (f"Error: The role '{interviewer_id}' matched multiple users: {ids}. "
                        "Please provide a specific user email or UUID.")

        if not user:
            return (f"Error: Could not resolve interviewer identifier '{interviewer_id}' to a user id. "
                    "Provide a UUID, email, full name, or an unambiguous role.")

        resolved_interviewer_id = user.id

    # Create interviews, validating application ids
    created_interviews = []
    for c in selected_candidates:
        app_id = c.get("application_id")
        if not app_id:
            return f"Error: Candidate entry missing 'application_id': {c}"

        if not is_valid_uuid(app_id):
            return f"Error: Invalid application_id '{app_id}' for candidate {c.get('name', '')}. Must be a UUID."

        # ensure application exists
        try:
            app_uuid = uuid.UUID(app_id)
        except Exception:
            return f"Error: application_id '{app_id}' is not a valid UUID."

        application = db.query(Application).filter(Application.id == app_uuid).first()
        if not application:
            return f"Error: No application found with id '{app_id}'."

        interview = Interview(
            application_id=application.id,
            interviewer_id=resolved_interviewer_id,
            scheduled_at=dt,
            status="scheduled"
        )
        db.add(interview)
        # capture id after flush/commit; SQLAlchemy will assign default on flush/commit
        created_interviews.append(interview)

    # commit once for all inserts
    db.commit()

    # Return created interview ids
    interview_ids = [str(i.id) for i in created_interviews]
    return f"Scheduled interviews for {len(created_interviews)} candidates at {dt.isoformat()}. Interview IDs: {interview_ids}"


@tool
def send_interview_emails(
    selected_candidates: List[Dict],
    meet_link: str,
    scheduled_at: str
) -> str:
    """
    Send interview invitation emails.
    """
    sender = os.getenv("SMTP_EMAIL")
    password = os.getenv("SMTP_PASSWORD")

    server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
    server.login(sender, password)

    for c in selected_candidates:
        body = f"""
Hello {c['name']},

You are shortlisted for the interview for the {c['job_title']} role.

📅 Time: {scheduled_at}
🔗 Meet Link: {meet_link}

Best regards,  
HR Team
"""
        msg = MIMEText(body)
        msg["Subject"] = "Interview Invitation"
        msg["From"] = sender
        msg["To"] = c["email"]

        server.sendmail(sender, c["email"], msg.as_string())

    server.quit()
    return "Interview invitation emails sent successfully."
