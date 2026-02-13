from datetime import datetime
from sqlalchemy.orm import Session
from db.postgres import SessionLocal
from models.hr_agent_models import Interview


# -----------------------------
# STEP 1: VALIDATION
# -----------------------------
def validate_interview_payload(payload: dict) -> None:
    required_fields = [
        "application_id",
        "interviewer_id",
        "interview_type",
        "start_time",
        "end_time"
    ]

    for field in required_fields:
        if field not in payload:
            raise ValueError(f"{field} is required")

    start = datetime.fromisoformat(payload["start_time"])
    end = datetime.fromisoformat(payload["end_time"])

    if start >= end:
        raise ValueError("start_time must be before end_time")


# -----------------------------
# STEP 2: SAVE TO DATABASE
# -----------------------------
def save_interview_to_db(payload: dict) -> Interview:
    db: Session = SessionLocal()

    try:
        interview = Interview(
            application_id=payload["application_id"],
            interviewer_id=payload["interviewer_id"],
            interview_type=payload["interview_type"],
            interview_mode=payload.get("interview_mode", "video"),
            start_time=datetime.fromisoformat(payload["start_time"]),
            end_time=datetime.fromisoformat(payload["end_time"]),
            status="scheduled"
        )

        db.add(interview)
        db.commit()
        db.refresh(interview)
        return interview

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# -----------------------------
# STEP 3: RETURN RESPONSE
# -----------------------------
def format_interview_response(interview: Interview) -> dict:
    return {
        "interview_id": str(interview.id),
        "status": interview.status,
        "interview_type": interview.interview_type,
        "start_time": interview.start_time.isoformat(),
        "end_time": interview.end_time.isoformat(),
        "mode": interview.interview_mode
    }


# -----------------------------
# PIPELINE ORCHESTRATOR
# -----------------------------
def schedule_interview_pipeline(payload: dict) -> dict:
    """
    Deterministic interview scheduling pipeline
    (No LLM, No tools, fully testable)
    """

    validate_interview_payload(payload)
    interview = save_interview_to_db(payload)
    return format_interview_response(interview)
