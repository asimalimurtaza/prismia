from datetime import datetime
from bson import ObjectId


INTERVIEW_FEEDBACK_SCHEMA = {
    "_id": "ObjectId",

    # Reference to interview from interviews collection
    "interview_id": "ObjectId (ref: interviews)",

    # Reference to candidate from candidates collection
    "candidate_id": "ObjectId (ref: candidates)",

    # Interviewer who submitted the feedback
    "interviewer_email": "string",

    # Scores out of 10
    "technical_score": "int (1-10)",
    "communication_score": "int (1-10)",
    "cultural_fit_score": "int (1-10)",

    # Qualitative feedback
    "strengths": "string",
    "weaknesses": "string",

    # Final decision: hired | rejected | on_hold
    "decision": "string",

    # Reasoning behind the decision
    "reasoning": "string",

    # Timestamps
    "submitted_at": "datetime",
    "created_at": "datetime",
}


def create_feedback_document(
    interview_id: ObjectId,
    candidate_id: ObjectId,
    interviewer_email: str,
    technical_score: int,
    communication_score: int,
    cultural_fit_score: int,
    strengths: str,
    weaknesses: str,
    decision: str,
    reasoning: str,
) -> dict:
    """
    Build a feedback document ready to insert into interview_feedback collection.
    """
    return {
        "interview_id": interview_id,
        "candidate_id": candidate_id,
        "interviewer_email": interviewer_email,
        "technical_score": technical_score,
        "communication_score": communication_score,
        "cultural_fit_score": cultural_fit_score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "decision": decision,
        "reasoning": reasoning,
        "submitted_at": datetime.utcnow(),
        "created_at": datetime.utcnow(),
    }