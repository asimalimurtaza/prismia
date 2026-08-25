from datetime import datetime
from sqlalchemy.orm import Session
from app.core.database.postgres import SessionLocal
from app.models.db_models import Interview


def validate_interview_payload(payload: dict) -> None:
    required_fields = ["application_id", "interviewer_id", "start_time"]
    for field in required_fields:
        if field not in payload:
            raise ValueError(f"{field} is required")


def save_interview_to_db(payload: dict) -> Interview:
    db: Session = SessionLocal()
    try:
        scheduled_dt = datetime.fromisoformat(payload["start_time"]) if isinstance(payload["start_time"], str) else payload["start_time"]
        interview = Interview(
            application_id=payload["application_id"],
            interviewer_id=payload["interviewer_id"],
            scheduled_at=scheduled_dt,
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


def format_interview_response(interview: Interview) -> dict:
    return {
        "interview_id": str(interview.id),
        "status": interview.status,
        "application_id": str(interview.application_id),
        "scheduled_at": interview.scheduled_at.isoformat() if interview.scheduled_at else None,
    }


def schedule_interview_pipeline(payload: dict) -> dict:
    validate_interview_payload(payload)
    interview = save_interview_to_db(payload)
    return format_interview_response(interview)
