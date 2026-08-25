import json
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.core.database.postgres import SessionLocal
from app.models.db_models import Interview, Application, Candidate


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
def aggregate_multi_interviewer_feedback(application_id: str) -> str:
    """
    Aggregates ratings and notes from multiple interviewers for a given candidate application.
    """
    db = SessionLocal()
    try:
        interviews = db.query(Interview).filter(Interview.application_id == application_id).all()
        if not interviews:
            return f"No interviews recorded for application ID {application_id}."

        ratings = [float(i.rating) for i in interviews if i.rating is not None]
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 0.0

        feedback_list = []
        for i in interviews:
            feedback_list.append({
                "interview_id": str(i.id),
                "interviewer_id": str(i.interviewer_id),
                "rating": float(i.rating) if i.rating is not None else None,
                "notes": i.feedback_notes or "No notes",
                "status": i.status
            })

        consensus = "STRONG HIRE" if avg_rating >= 4.0 else ("HIRE" if avg_rating >= 3.5 else "REJECT/REVIEW")

        summary = {
            "application_id": application_id,
            "total_interviews": len(interviews),
            "average_rating": avg_rating,
            "hiring_consensus": consensus,
            "detailed_feedback": feedback_list
        }
        return json.dumps(summary, indent=2)
    finally:
        db.close()


@tool
def analyze_feedback_sentiment(feedback_notes: str) -> str:
    """
    Analyzes interviewer text notes for positive and negative sentiment signals.
    """
    if not feedback_notes:
        return "Feedback notes are empty."

    notes_lower = feedback_notes.lower()
    positive_keywords = ["strong", "excellent", "great", "passed", "proficient", "recommended", "awesome", "smart"]
    negative_keywords = ["weak", "poor", "failed", "struggled", "lacks", "concerning", "reject", "slow"]

    pos_count = sum(1 for w in positive_keywords if w in notes_lower)
    neg_count = sum(1 for w in negative_keywords if w in notes_lower)

    if pos_count > neg_count:
        sentiment = "POSITIVE"
    elif neg_count > pos_count:
        sentiment = "NEGATIVE"
    else:
        sentiment = "NEUTRAL"

    return json.dumps({
        "sentiment": sentiment,
        "positive_signals_detected": pos_count,
        "negative_signals_detected": neg_count,
        "notes_sample": feedback_notes[:120] + "..." if len(feedback_notes) > 120 else feedback_notes
    }, indent=2)


@tool
def auto_advance_candidate_stage(application_id: str, threshold_score: float = 4.0) -> str:
    """
    Automatically advances candidate application status in PostgreSQL to 'offered' or 'rejected' based on average scorecard.
    """
    db = SessionLocal()
    try:
        app_record = db.query(Application).filter(Application.id == application_id).first()
        if not app_record:
            return f"Application ID {application_id} not found."

        interviews = db.query(Interview).filter(Interview.application_id == application_id).all()
        ratings = [float(i.rating) for i in interviews if i.rating is not None]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0.0

        new_status = "offered" if avg_rating >= threshold_score else "rejected"
        app_record.status = new_status

        cand = db.query(Candidate).filter(Candidate.id == app_record.candidate_id).first()
        if cand:
            cand.status = new_status

        db.commit()
        return f"Application {application_id} candidate status automatically updated to '{new_status}' (Avg Rating: {round(avg_rating, 2)})."
    except Exception as e:
        db.rollback()
        return f"Error updating stage: {str(e)}"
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
            "interview_id": str(interview.id),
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
        tools = [
            submit_interview_feedback,
            aggregate_multi_interviewer_feedback,
            analyze_feedback_sentiment,
            auto_advance_candidate_stage,
            generate_candidate_scorecard
        ]
        super().__init__(llm, tools, name="EvaluationAgent")
