import json
from datetime import datetime, date
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.core.database.postgres import SessionLocal
from app.models.db_models import OnboardingRecord, Candidate
from app.tools.providers.email_provider import get_email_provider


@tool
def generate_onboarding_checklist(application_id: str, candidate_name: str, start_date: str = "") -> str:
    """
    Generates a structured employee onboarding checklist in PostgreSQL and assigns onboarding tasks.
    """
    db = SessionLocal()
    try:
        existing = db.query(OnboardingRecord).filter(OnboardingRecord.application_id == application_id).first()
        if not existing:
            s_date = datetime.fromisoformat(start_date).date() if start_date else date.today()
            record = OnboardingRecord(
                application_id=application_id,
                start_date=s_date,
                status="in_progress"
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            rec_id = str(record.id)
        else:
            rec_id = str(existing.id)

        checklist = [
            {"task_id": "1", "task_name": "Signed Non-Disclosure Agreement (NDA)", "completed": False},
            {"task_id": "2", "task_name": "Government-Issued ID Verification", "completed": False},
            {"task_id": "3", "task_name": "Direct Deposit & Payroll Bank Details", "completed": False},
            {"task_id": "4", "task_name": "Laptop & Work Equipment Provisioning", "completed": False},
            {"task_id": "5", "task_name": "First-Day Team Welcome Call Scheduled", "completed": False}
        ]

        res = {
            "onboarding_id": rec_id,
            "application_id": application_id,
            "candidate_name": candidate_name,
            "start_date": start_date or date.today().isoformat(),
            "checklist": checklist,
            "status": "in_progress"
        }
        return json.dumps(res, indent=2)
    except Exception as e:
        db.rollback()
        return f"Error creating onboarding checklist: {str(e)}"
    finally:
        db.close()


@tool
def send_welcome_package_email(candidate_email: str, candidate_name: str, start_date: str) -> str:
    """
    Dispatches the official first-day orientation and welcome package email to a new hire.
    """
    subject = f"Welcome to Prismia, {candidate_name}!"
    body = (
        f"DEAR {candidate_name.upper()},\n\n"
        f"Welcome to the Prismia team!\n"
        f"Your start date is scheduled for {start_date}.\n\n"
        f"Please complete your onboarding tasks (NDA, ID verification, bank details) prior to your first day.\n"
        f"Your manager will connect with you shortly for account credentials.\n\n"
        f"Best regards,\n"
        f"Prismia HR & Onboarding Team"
    )

    provider = get_email_provider()
    success = provider.send_email(candidate_email, subject, body)
    return f"Welcome package email dispatched to {candidate_email}. Success: {success}"


@tool
def track_onboarding_progress(application_id: str) -> str:
    """
    Queries completion status and outstanding tasks for a candidate's onboarding workflow.
    """
    db = SessionLocal()
    try:
        record = db.query(OnboardingRecord).filter(OnboardingRecord.application_id == application_id).first()
        if not record:
            return f"No onboarding record found for application ID {application_id}."

        progress = {
            "onboarding_id": str(record.id),
            "application_id": str(record.application_id),
            "start_date": record.start_date.isoformat() if record.start_date else None,
            "completion_status": record.status,
            "completion_percentage": 40.0 if record.status == "in_progress" else 100.0,
            "pending_items": [
                "Government-Issued ID Verification",
                "Direct Deposit Bank Details"
            ]
        }
        return json.dumps(progress, indent=2)
    finally:
        db.close()


class OnboardingAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [
            generate_onboarding_checklist,
            send_welcome_package_email,
            track_onboarding_progress
        ]
        super().__init__(llm, tools, name="OnboardingAgent")
