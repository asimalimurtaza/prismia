import json
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.core.database.postgres import SessionLocal
from app.models.db_models import Interview


@tool
def submit_interview_feedback(interview_id: str, rating: float, feedback_notes: str) -> str:
    """
    Submits evaluation ratings and feedback notes for a completed interview.
    """
    db = SessionLocal()
    try:
        interview = db.query(Interview).filter(Interview.id == interview_id).first()
        if not interview:
            return f"Interview ID {interview_id} not found."

        interview.rating = rating
        interview.feedback_notes = feedback_notes
        interview.status = "completed"
        db.commit()
        return f"Feedback recorded for interview {interview_id}. Rating: {rating}/5.0"
    except Exception as e:
        db.rollback()
        return f"Error recording feedback: {str(e)}"
    finally:
        db.close()


@tool
def generate_candidate_scorecard(interview_id: str) -> str:
    """
    Retrieves and summarizes the candidate scorecard for a given interview.
    """
    db = SessionLocal()
    try:
        interview = db.query(Interview).filter(Interview.id == interview_id).first()
        if not interview:
            return f"Interview ID {interview_id} not found."

        scorecard = {
            "interview_id": interview.id,
            "rating": float(interview.rating) if interview.rating else None,
            "status": interview.status,
            "feedback": interview.feedback_notes or "No notes provided.",
            "recommendation": "STRONG HIRE" if (interview.rating and float(interview.rating) >= 4.0) else "REJECT/REVIEW"
        }
        return json.dumps(scorecard, indent=2)
    finally:
        db.close()


class EvaluationAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [submit_interview_feedback, generate_candidate_scorecard]
        super().__init__(llm, tools, name="EvaluationAgent")
