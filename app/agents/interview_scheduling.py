import json
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.services.interview_service import schedule_interview_pipeline
from app.tools.providers.calendar_provider import get_calendar_provider
from app.core.database.postgres import SessionLocal
from app.models.db_models import Interview
from datetime import datetime


@tool
def get_available_slots(interviewer_email: str, date_str: str) -> str:
    """
    Queries calendar provider for available interviewer slots on a given date (YYYY-MM-DD).
    """
    cal = get_calendar_provider()
    slots = cal.get_available_slots(interviewer_email, date_str)
    return json.dumps(slots, indent=2)


@tool
def book_interview_slot(application_id: str, interviewer_id: str, candidate_email: str, start_time: str) -> str:
    """
    Books an interview slot, saves to PostgreSQL, and generates a video meeting URL (Google Meet/Zoom).
    """
    try:
        res = schedule_interview_pipeline({
            "application_id": application_id,
            "interviewer_id": interviewer_id,
            "start_time": start_time
        })
        
        cal = get_calendar_provider()
        event_info = cal.create_calendar_event(
            interviewer_email=interviewer_id,
            candidate_email=candidate_email,
            start_time=start_time,
            title="Technical Candidate Interview"
        )
        
        res["meeting_join_url"] = event_info.get("join_url")
        res["event_id"] = event_info.get("event_id")

        return json.dumps({"status": "success", "interview": res}, indent=2)
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@tool
def reschedule_interview(interview_id: str, new_start_time: str) -> str:
    """
    Reschedules an existing scheduled interview to a new date/time in PostgreSQL.
    """
    db = SessionLocal()
    try:
        interview = db.query(Interview).filter(Interview.id == interview_id).first()
        if not interview:
            return f"Interview ID {interview_id} not found."

        new_dt = datetime.fromisoformat(new_start_time)
        interview.scheduled_at = new_dt
        interview.status = "rescheduled"
        db.commit()

        return json.dumps({
            "status": "success",
            "message": f"Interview {interview_id} rescheduled to {new_start_time}.",
            "interview_id": str(interview.id),
            "new_start_time": new_start_time
        }, indent=2)
    except Exception as e:
        db.rollback()
        return f"Error rescheduling interview: {str(e)}"
    finally:
        db.close()


@tool
def cancel_interview(interview_id: str, reason: str = "") -> str:
    """
    Cancels an existing interview in PostgreSQL.
    """
    db = SessionLocal()
    try:
        interview = db.query(Interview).filter(Interview.id == interview_id).first()
        if not interview:
            return f"Interview ID {interview_id} not found."

        interview.status = "cancelled"
        db.commit()

        return json.dumps({
            "status": "success",
            "message": f"Interview {interview_id} has been cancelled. Reason: {reason or 'N/A'}"
        }, indent=2)
    except Exception as e:
        db.rollback()
        return f"Error cancelling interview: {str(e)}"
    finally:
        db.close()


class InterviewSchedulingAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [
            get_available_slots,
            book_interview_slot,
            reschedule_interview,
            cancel_interview
        ]
        super().__init__(llm, tools, name="InterviewSchedulingAgent")
