from langchain_core.tools import tool
from tools.hr_interview_feedback.internal.feedback_service import (
    submit_interview_feedback,
    get_feedback_by_interview,
    update_interview_status as _update_interview_status,
    get_llm_decision,
)


@tool
def submit_feedback(
    interview_id: str,
    technical_score: int,
    communication_score: int,
    cultural_fit_score: int,
    strengths: str,
    weaknesses: str,
    decision: str,
    reasoning: str,
) -> dict:
    """
    Submit feedback after an interview is completed.
    Saves scores, decision and reasoning to interview_feedback collection.
    Also automatically marks the interview status as completed.

    Args:
        interview_id: MongoDB ObjectId string of the interview
        technical_score: Technical ability score between 1 and 10
        communication_score: Communication skill score between 1 and 10
        cultural_fit_score: Cultural fit score between 1 and 10
        strengths: Candidate strengths observed during interview
        weaknesses: Candidate weaknesses observed during interview
        decision: Final decision — must be 'hired', 'rejected', or 'on_hold'
        reasoning: Explanation for the decision

    Returns:
        dict with feedback_id and confirmation, or error message
    """

    # Validate scores
    for score_name, score_val in [
        ("technical_score", technical_score),
        ("communication_score", communication_score),
        ("cultural_fit_score", cultural_fit_score),
    ]:
        if not (1 <= score_val <= 10):
            return {"error": f"{score_name} must be between 1 and 10"}

    # Validate decision
    if decision not in ("hired", "rejected", "on_hold"):
        return {"error": "decision must be 'hired', 'rejected', or 'on_hold'"}

    feedback_data = {
        "technical_score": technical_score,
        "communication_score": communication_score,
        "cultural_fit_score": cultural_fit_score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "decision": decision,
        "reasoning": reasoning,
    }

    return submit_interview_feedback(interview_id, feedback_data)


@tool
def get_interview_feedback(interview_id: str) -> dict:
    """
    Retrieve submitted feedback for a specific interview.

    Args:
        interview_id: MongoDB ObjectId string of the interview

    Returns:
        dict with full feedback details or error message
    """
    return get_feedback_by_interview(interview_id)


@tool
def update_interview_status(interview_id: str, status: str) -> dict:
    """
    Manually update the status of an interview.

    Valid statuses:
    - scheduled  → interview is booked
    - completed  → interview finished (set automatically on feedback submit)
    - cancelled  → interview was cancelled
    - pending    → interview needs rescheduling

    Args:
        interview_id: MongoDB ObjectId string of the interview
        status: New status string

    Returns:
        dict with updated status confirmation or error
    """
    return _update_interview_status(interview_id, status)

@tool
def suggest_interview_decision(
    interview_id: str,
    technical_score: int,
    communication_score: int,
    cultural_fit_score: int,
    strengths: str,
    weaknesses: str,
) -> dict:
    """
    Based on the job description and interview scores,
    use LLM to suggest hired / rejected / on_hold decision with reasoning.
    Call this BEFORE submit_feedback so the interviewer can review the suggestion.

    Args:
        interview_id: MongoDB ObjectId string of the interview
        technical_score: Technical ability score between 1 and 10
        communication_score: Communication skill score between 1 and 10
        cultural_fit_score: Cultural fit score between 1 and 10
        strengths: Candidate strengths observed during interview
        weaknesses: Candidate weaknesses observed during interview

    Returns:
        dict with suggested decision and reasoning
    """
    return get_llm_decision(
        interview_id=interview_id,
        technical_score=technical_score,
        communication_score=communication_score,
        cultural_fit_score=cultural_fit_score,
        strengths=strengths,
        weaknesses=weaknesses,
    )