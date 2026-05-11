from datetime import datetime
from bson import ObjectId
from databases.mongo_db import db
from models.hr_interviews.interview_feedback import create_feedback_document
from langchain_groq import ChatGroq
import os


VALID_STATUSES = {"scheduled", "completed", "cancelled", "pending"}


def submit_interview_feedback(interview_id: str, feedback_data: dict) -> dict:
    interviews_col = db["interviews"]
    feedback_col = db["interview_feedback"]

    # 1. Validate interview_id format
    try:
        interview_oid = ObjectId(interview_id)
    except Exception:
        return {"error": "Invalid interview_id format"}

    # 2. Check interview exists
    interview = interviews_col.find_one({"_id": interview_oid})
    if not interview:
        return {"error": "Interview not found"}

    # 3. Prevent duplicate feedback
    existing = feedback_col.find_one({"interview_id": interview_oid})
    if existing:
        return {"error": "Feedback already submitted for this interview"}

    # 4. Build document using model
    doc = create_feedback_document(
        interview_id=interview_oid,
        candidate_id=interview["candidate_id"],
        interviewer_email=interview.get("interviewer_email", ""),
        technical_score=feedback_data["technical_score"],
        communication_score=feedback_data["communication_score"],
        cultural_fit_score=feedback_data["cultural_fit_score"],
        strengths=feedback_data["strengths"],
        weaknesses=feedback_data["weaknesses"],
        decision=feedback_data["decision"],
        reasoning=feedback_data["reasoning"],
    )

    # 5. Insert feedback
    result = feedback_col.insert_one(doc)

    # 6. Update interview status to completed
    interviews_col.update_one(
        {"_id": interview_oid},
        {"$set": {
            "status": "completed",
            "updated_at": datetime.utcnow()
        }}
    )

    return {
        "success": True,
        "feedback_id": str(result.inserted_id),
        "interview_id": interview_id,
        "candidate_id": str(interview["candidate_id"]),
        "decision": feedback_data["decision"]
    }


def get_feedback_by_interview(interview_id: str) -> dict:
    feedback_col = db["interview_feedback"]

    try:
        interview_oid = ObjectId(interview_id)
    except Exception:
        return {"error": "Invalid interview_id format"}

    doc = feedback_col.find_one({"interview_id": interview_oid})
    if not doc:
        return {"error": "No feedback found for this interview"}

    # Convert ObjectIds to strings for JSON serialization
    doc["_id"] = str(doc["_id"])
    doc["interview_id"] = str(doc["interview_id"])
    doc["candidate_id"] = str(doc["candidate_id"])
    doc["submitted_at"] = doc["submitted_at"].isoformat()
    doc["created_at"] = doc["created_at"].isoformat()

    return doc


def update_interview_status(interview_id: str, new_status: str) -> dict:
    interviews_col = db["interviews"]

    if new_status not in VALID_STATUSES:
        return {"error": f"Invalid status. Must be one of: {VALID_STATUSES}"}

    try:
        interview_oid = ObjectId(interview_id)
    except Exception:
        return {"error": "Invalid interview_id format"}

    interview = interviews_col.find_one({"_id": interview_oid})
    if not interview:
        return {"error": "Interview not found"}

    interviews_col.update_one(
        {"_id": interview_oid},
        {"$set": {
            "status": new_status,
            "updated_at": datetime.utcnow()
        }}
    )

    return {
        "success": True,
        "interview_id": interview_id,
        "status": new_status,
        "updated_at": datetime.utcnow().isoformat()
    }

def get_llm_decision(
    interview_id: str,
    technical_score: int,
    communication_score: int,
    cultural_fit_score: int,
    strengths: str,
    weaknesses: str,
) -> dict:
    """
    Fetch job description from jobs collection using interview's job_id,
    then ask LLM to suggest hired/rejected/on_hold based on scores and JD.
    """
    interviews_col = db["interviews"]
    jobs_col = db["jobs"]

    # 1. Get interview to find job_id
    try:
        interview_oid = ObjectId(interview_id)
    except Exception:
        return {"error": "Invalid interview_id format"}

    interview = interviews_col.find_one({"_id": interview_oid})
    if not interview:
        return {"error": "Interview not found"}

    job_id = interview.get("job_id")
    if not job_id:
        return {"error": "No job_id found on this interview document"}

    # 2. Fetch job description
    job = jobs_col.find_one({"_id": job_id})
    if not job:
        return {"error": "Job not found"}

    job_title = job.get("title", "Unknown Role")
    job_description = job.get("description", "")
    required_skills = ", ".join(job.get("required_skills", []))
    min_experience = job.get("min_experience_years", "N/A")
    education = job.get("education_requirement", "N/A")

    # 3. Build prompt
    prompt = f"""
You are an expert HR evaluator. Based on the job requirements and interview scores below,
suggest whether the candidate should be hired, rejected, or put on hold.

JOB DETAILS:
- Title: {job_title}
- Description: {job_description}
- Required Skills: {required_skills}
- Minimum Experience: {min_experience} years
- Education Requirement: {education}

INTERVIEW SCORES (out of 10):
- Technical Score: {technical_score}
- Communication Score: {communication_score}
- Cultural Fit Score: {cultural_fit_score}

QUALITATIVE FEEDBACK:
- Strengths: {strengths}
- Weaknesses: {weaknesses}

Based on all of the above, provide:
1. Decision: MUST be exactly one of: hired / rejected / on_hold
2. Reasoning: A clear 2-3 sentence explanation for your decision

Respond in this exact format:
Decision: <hired|rejected|on_hold>
Reasoning: <your reasoning here>
"""

    # 4. Call LLM
    try:
        llm = ChatGroq(
            model=os.getenv("MODEL", "llama-3.3-70b-versatile"),
            temperature=0.1
        )
        response = llm.invoke(prompt)
        content = response.content.strip()

        # 5. Parse response
        lines = content.split("\n")
        decision = None
        reasoning = None

        for line in lines:
            if line.lower().startswith("decision:"):
                decision = line.split(":", 1)[1].strip().lower()
            elif line.lower().startswith("reasoning:"):
                reasoning = line.split(":", 1)[1].strip()

        if decision not in ("hired", "rejected", "on_hold"):
            return {"error": f"LLM returned unexpected decision: {decision}"}

        return {
            "decision": decision,
            "reasoning": reasoning,
            "job_title": job_title
        }

    except Exception as e:
        return {"error": f"LLM call failed: {str(e)}"}