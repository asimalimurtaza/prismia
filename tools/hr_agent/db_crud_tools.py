from langchain_core.tools import tool
from db.postgres import get_db
from models.hr_agent_models import Candidate
import csv

#done
# plain DB function
def insert_candidate(first_name: str, last_name: str, email: str, phone: str, status: str) -> str:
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

#done
@tool
def fetch_candidate_details(candidate_name: str) -> str:
    """
   fwetches details of a candidate given their first name or last name or any name in between.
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

#done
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

#done
@tool 
def add_candidate(first_name: str, last_name: str, email: str, phone: str, status: str) -> str:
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
    return insert_candidate(first_name, last_name, email, phone, status)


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


@tool
def delete_candidate(candidate_email: str) -> str:
    """
    Deletes a candidate from the database.
    """
    db = next(get_db())
    candidate = db.query(Candidate).filter(Candidate.email == candidate_email).first()

    if not candidate:
        return "Candidate not found."

    db.delete(candidate)
    db.commit()
    return f"Candidate {candidate_email} deleted successfully."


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


# @tool
# def bulk_add_candidates(candidates: list) -> str:
#     """
#     Adds multiple candidates to the database.
#     Expects a list of dicts from parse_candidate_file.
#     """
#     db = next(get_db())
#     created = 0

#     for c in candidates:
#         if not c.get("email"):
#             continue

#         exists = db.query(Candidate).filter(
#             Candidate.email == c["email"]
#         ).first()

#         if exists:
#             continue

#         new_candidate = Candidate(
#             first_name=c.get("first_name"),
#             last_name=c.get("last_name"),
#             email=c.get("email"),
#             phone=c.get("phone")
#         )
#         db.add(new_candidate)
#         created += 1

#     db.commit()
#     return f"{created} candidates added successfully."


@tool
def candidate_exists(email: str) -> bool:
    """
    Checks if a candidate already exists by email.
    """
    db = next(get_db())
    return db.query(Candidate).filter(Candidate.email == email).first() is not None


@tool
def count_candidates() -> int:
    """
    Returns total number of candidates.
    """
    db = next(get_db())
    return db.query(Candidate).count()
