"""
Interview scheduling tools for HR agent.
Orchestrates fetching candidates, selecting top candidates, creating interview links, 
scheduling interviews, and sending invitation emails.
"""
from langchain_core.tools import tool
from models.hr_agent_models import Candidate, Application, ResumeScreening, Job, Interview
from datetime import timedelta
from typing import List, Dict

# Import modular helpers from internal directory
from tools.hr_interview_scheduling.internal.datetime_utils import parse_datetime
from tools.hr_interview_scheduling.internal.interviewer_resolver import resolve_interviewer_id
from tools.hr_interview_scheduling.internal.application_validator import (
    validate_application_exists,
    validate_candidate_entry
)
from tools.hr_interview_scheduling.internal.email_utils import send_interview_invitation_emails
from tools.hr_interview_scheduling.internal.db_session import db_session


@tool
def fetch_candidates_status(job_title: str) -> List[Dict]:
    """
    Fetch screened candidates with resume scores for a given job title.
    
    Args:
        job_title (str): Job title to search for (partial match accepted).
    
    Returns:
        List[Dict]: List of candidates with scores and application IDs.
    """
    with db_session() as db:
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
    Select top N candidates above a minimum score threshold.
    
    Ranks candidates by average of role_fit_score and skill_match_score,
    then returns the top N candidates above the minimum score.
    
    Args:
        candidates (List[Dict]): List of candidate dictionaries from fetch_candidates_status.
        min_score (float): Minimum score threshold (default: 70.0).
        limit (int): Maximum number of candidates to return (default: 5).
    
    Returns:
        List[Dict]: Top candidates ranked by average score.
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
    Generate a mock Google Meet link for interview.
    
    Converts natural language datetime strings into real datetime objects
    and returns a 30-minute meeting window.
    
    Args:
        start_time (str): Natural language start time (e.g., "tomorrow 3pm", "next Monday 10am").
    
    Returns:
        dict: Meeting details with meet_link, event_id, start_time, end_time.
              If parsing fails, returns {"error": error_message}.
    """
    try:
        start_dt = parse_datetime(start_time)
        end_dt = start_dt + timedelta(minutes=30)

        return {
            "meet_link": "https://meet.mock/interview123",
            "event_id": "mock_event_123",
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat()
        }
    except ValueError as e:
        return {"error": str(e)}


@tool
def schedule_interviews(
        selected_candidates: List[Dict],
        interviewer_id: str,
        scheduled_at: str
) -> str:
    """
    Create interview records in the database with natural language datetime.
    
    Validates all candidates and applications, resolves the interviewer identifier
    to a valid user ID, then creates Interview records in the database.
    
    Args:
        selected_candidates (List[Dict]): List of selected candidates (must have 'application_id').
        interviewer_id (str): Interviewer identifier. Can be:
            - UUID string (preferred)
            - Email address
            - Full or partial name
            - Role (only accepted if unambiguously matches one user)
        scheduled_at (str): Interview scheduled time as natural language string.
    
    Returns:
        str: Success message with interview IDs, or error message.
    """
    # Parse natural language datetime
    try:
        dt = parse_datetime(scheduled_at)
    except ValueError as e:
        return f"Error: {str(e)}"

    # Use a DB session context manager for stability
    try:
        with db_session() as db:
            # Resolve interviewer identifier to a UUID
            try:
                resolved_interviewer_id = resolve_interviewer_id(db, interviewer_id)
            except ValueError as e:
                return f"Error: {str(e)}"

            created_interviews = []
            for candidate in selected_candidates:
                # Validate candidate entry
                try:
                    validate_candidate_entry(candidate)
                except ValueError as e:
                    # rollback will be automatic because session is closed; return error
                    return f"Error: {str(e)}"

                # Validate and fetch application
                try:
                    app_id = candidate.get("application_id")
                    app_uuid = validate_application_exists(db, app_id)
                except ValueError as e:
                    return f"Error: {str(e)}"

                # Create interview record
                interview = Interview(
                    application_id=app_uuid,
                    interviewer_id=resolved_interviewer_id,
                    scheduled_at=dt,
                    status="scheduled"
                )
                db.add(interview)
                created_interviews.append(interview)

            # Commit all interviews at once
            try:
                db.commit()
            except Exception as e:
                db.rollback()
                return f"Error: Failed to commit interviews: {str(e)}"

            # Return success with created interview IDs
            interview_ids = [str(i.id) for i in created_interviews]
            return (
                f"Scheduled interviews for {len(created_interviews)} candidates at {dt.isoformat()}. "
                f"Interview IDs: {interview_ids}"
            )

    except Exception as e:
        return f"Error: Database session failed: {str(e)}"


@tool
def send_interview_emails(
    selected_candidates: List[Dict],
    meet_link: str,
    scheduled_at: str
) -> str:
    """
    Send interview invitation emails to selected candidates.
    
    Sends personalized email invitations with meeting link and scheduled time.
    
    Args:
        selected_candidates (List[Dict]): List of candidates with 'name', 'email', 'job_title'.
        meet_link (str): Google Meet link to include in email.
        scheduled_at (str): Scheduled interview time (formatted string).
    
    Returns:
        str: Success message or error message.
    """
    try:
        return send_interview_invitation_emails(selected_candidates, meet_link, scheduled_at)
    except Exception as e:
        return f"Error: Failed to send interview emails: {str(e)}"
