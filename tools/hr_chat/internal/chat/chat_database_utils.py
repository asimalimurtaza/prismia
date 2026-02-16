from sqlalchemy import text
from databases.postgres import get_db
import json
from models.hr_agent_models import Candidate

#done
# plain DB function, don't touch this. this is not used by agent, it is used by add candidates function below from files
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

#done. this function uses above function to bulk insert. not an AGENT TOOL!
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

def insert_session(session_id: str, goal: str | None) -> None:
    db = next(get_db())
    db.execute(
        text("""
            INSERT INTO hr_chat_sessions (id, last_goal)
            VALUES (:id, :goal)
            ON CONFLICT (id)
            DO UPDATE SET
                last_goal = EXCLUDED.last_goal,
                updated_at = now()
        """),
        {
            "id": session_id,
            "goal": goal
        }
    )
    db.commit()

def insert_message(uuid: str, session_id: str, role: str, content: str) -> None:
    db = next(get_db())
    db.execute(
        text("""
            INSERT INTO hr_chat_messages (id, session_id, role, content)
            VALUES (:id, :session_id, :role, :content)
        """),
        {
            "id": uuid,
            "session_id": session_id,
            "role": role,
            "content": content
        }
    )
    db.commit()


def insert_action(
    uuid: str,
    session_id: str,
    tool_name: dict,
    args: dict,
    result: str
) -> None:
    db = next(get_db())
    db.execute(
        text("""
            INSERT INTO hr_chat_actions
                (id, session_id, tool_name, tool_args, tool_result)
            VALUES (:id, :session_id, :tool_name, :tool_args, :tool_result)
        """),
        {
            "id": uuid,
            "session_id": session_id,
            "tool_name": json.dumps(tool_name),
            "tool_args": json.dumps(args),
            "tool_result": result
        }
    )
    db.commit()


def search_employees_in_db(query: str) -> list:
    db = next(get_db())
    employees = db.execute(
        text("""
            SELECT id, first_name, last_name, email, phone, job_position, status
            FROM employees
            WHERE first_name ILIKE :q
               OR last_name ILIKE :q
               OR email ILIKE :q
               OR phone ILIKE :q
        """),
        {"q": f"%{query}%"}
    ).fetchall()

    return [
        {
            "id": e.id,
            "name": f"{e.first_name} {e.last_name}",
            "email": e.email,
            "phone": e.phone,
            "job_position": e.job_position,
            "status": e.status
        }
        for e in employees
    ]
