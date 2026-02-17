from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from databases.postgres import get_db
from models.hr_agent_models import Candidate
from workflows.chat_workflows.sub_workflows.resume_screening_sequential import resume_workflow_sequential_app
from workflows.chat_workflows.sub_workflows.resume_screening_workflow import resume_workflow_app, ResumeWorkflowState
from workflows.interview_scheduling_workflows.interview_scheduling_workflow import (
    interview_workflow_app,
    InterviewWorkflowState
)

#done
@tool
def fetch_candidate_details(candidate_name: str) -> str:
    """
    Fetches details of a candidate given their first name or last name or any name in between.
    Args:
        candidate_name (str): The name of the candidate.
    Returns:
        Candidate object details in string format.
    """
    db = next(get_db())
    candidate = db.query(Candidate).filter(
        (Candidate.first_name.ilike(f"%{candidate_name}%")) |
        (Candidate.last_name.ilike(f"%{candidate_name}%"))
    ).first()
    return f"Candidate Details: Name: {candidate.first_name} {candidate.last_name}, Email: {candidate.email}, Phone: {candidate.phone}, Status: {candidate.status}" if candidate else "Candidate not found."


#done. this tool is used by agent to add candidate by prompt
@tool
def add_candidate_agent(first_name: str, last_name: str, email: str, phone: str, status: str) -> str:
    """
    Adds a new candidate to the database.
    Args:
        first_name (str): The first name of the candidate.
        last_name (str): The last name of the candidate.
        email (str): The email of the candidate.
        phone (str): The phone number of the candidate.
        status (str): The status of the candidate.
    Returns:
        str: Confirmation message.
    """
    db = next(get_db())
    new_candidate = Candidate(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        status=status
    )
    db.add(new_candidate)
    db.commit()
    return f"Candidate {first_name} {last_name} added successfully."


@tool
def update_candidate(
    first_name: str = None,
    last_name: str = None,
    email: str = None,
    phone: str = None,
    status: str = None
) -> str:
    """
    Updates candidate details by searching with email.
    """
    db = next(get_db())
    candidate = db.query(Candidate).filter(Candidate.email == email).first()

    if not candidate:
        return "Candidate not found."

    if first_name:
        candidate.first_name = first_name
    if last_name:
        candidate.last_name = last_name
    if email:
        candidate.email = email
    if phone:
        candidate.phone = phone
    if status:
        candidate.status = status

    db.commit()
    return f"Candidate {candidate.first_name} {candidate.last_name} updated successfully."

#done
@tool
def delete_candidate(candidate_email: str) -> str:
    """
    Deletes a candidate from the database using email.

    Args:
        candidate_email (str): The email of the candidate to delete.
    Returns:
        str: Confirmation message.
    """
    db = next(get_db())
    candidate = db.query(Candidate).filter(Candidate.email == candidate_email).first()

    if not candidate:
        return "Candidate not found."

    db.delete(candidate)
    db.commit()
    return f"Candidate {candidate_email} deleted successfully."

#done
@tool
def list_candidates(limit: int = 20, offset: int = 0) -> list:
    """
    Lists candidates with pagination.
    """
    db = next(get_db())
    candidates = (
        db.query(Candidate)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        {
            "id": c.id,
            "name": f"{c.first_name} {c.last_name}",
            "email": c.email,
            "phone": c.phone,
            "status": c.status
        }
        for c in candidates
    ]

#done
@tool
def search_candidates_by_status(status: str) -> list:
    """
    Returns candidates filtered by status.
    """
    db = next(get_db())
    candidates = db.query(Candidate).filter(
        Candidate.status.ilike(f"%{status}%")
    ).all()

    return [
        {
            "name": f"{c.first_name} {c.last_name}",
            "email": c.email,
            "status": c.status
        }
        for c in candidates
    ]

#done
@tool
def candidate_exists(email: str) -> bool:
    """
    Checks if a candidate already exists by email.
    """
    db = next(get_db())
    return db.query(Candidate).filter(Candidate.email == email).first() is not None

#done
@tool
def count_candidates() -> int:
    """
    Returns total number of candidates.
    """
    db = next(get_db())
    return db.query(Candidate).count()

# tool for calling the resume screening workflow
@tool
def resume_screening_workflow(session_id: str, message: str, job_role: str) -> str:
    """
    Invokes the resume screening workflow with the given session ID and message.
    Args:
        session_id (str): The session identifier.
        message (str): The user message to process (the user message for resume related action).
        job_role (str): The job role for which the resume screening is being performed.
    Returns:
        str: The result from the resume screening workflow.
    """
    initial_state = ResumeWorkflowState({
        "session_id": session_id,
        "messages": [HumanMessage(content=message)],
        "job_role": job_role
    })
    result = resume_workflow_app.invoke(initial_state)
    return result

@tool
def interview_scheduling_workflow(session_id: str, message: str) -> str:
    """
    Invokes the interview scheduling workflow.
    Args:
        session_id: a unique str session id
        message: str message of user
    Returns:
        str: a str message of result
    """
    initial_state = InterviewWorkflowState({
        "session_id": session_id,
        "messages": [HumanMessage(content=message)]
    })
    result = interview_workflow_app.invoke(initial_state)

    msgs = result.get("messages", [])
    ai_msgs = [m for m in msgs if m.type == "ai"]

    if not ai_msgs:
        return "Interview scheduling completed, but no response was generated."

    return ai_msgs[-1].content

@tool
def resume_screening_workflow_sequential_full(session_id: str, message: str, job_role: str) -> str:
    """
    Invokes the resume screening workflow with the given session ID and message.
    Args:
        session_id (str): The session identifier.
        message (str): The user message to process (the user message for resume related action).
        job_role (str): The job role for which the resume screening is being performed.
    Returns:
        str: The result from the resume screening workflow.
    """
    initial_state = ResumeWorkflowState({
        "session_id": session_id,
        "messages": [HumanMessage(content=message)],
        "job_role": job_role
    })
    result = resume_workflow_sequential_app.invoke(initial_state)
    return result
