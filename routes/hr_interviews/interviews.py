from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from tools.hr_interview_feedback.internal.feedback_service import (
    submit_interview_feedback,
    get_llm_decision
)

router = APIRouter(prefix="/interviews", tags=["Interviews"])


class FeedbackPayload(BaseModel):
    technical_score: int
    communication_score: int
    cultural_fit_score: int
    strengths: str
    weaknesses: str
    decision: str
    reasoning: str


class SuggestPayload(BaseModel):
    technical_score: int
    communication_score: int
    cultural_fit_score: int
    strengths: str
    weaknesses: str


@router.post("/{interview_id}/feedback")
async def submit_feedback(interview_id: str, payload: FeedbackPayload):
    result = submit_interview_feedback(interview_id, payload.model_dump())
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{interview_id}/suggest-decision")
async def suggest_decision(interview_id: str, payload: SuggestPayload):
    result = get_llm_decision(
        interview_id=interview_id,
        technical_score=payload.technical_score,
        communication_score=payload.communication_score,
        cultural_fit_score=payload.cultural_fit_score,
        strengths=payload.strengths,
        weaknesses=payload.weaknesses,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result