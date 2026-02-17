"""
Interviewer identifier resolution utilities.
Resolves interviewer identifiers (UUID, email, name, or role) to user IDs.
"""
from sqlalchemy.orm import Session
from models.hr_agent_models import User
from tools.hr_interview_scheduling.internal.uuid_utils import is_valid_uuid, to_uuid
import uuid


def resolve_interviewer_id(db: Session, identifier: str) -> uuid.UUID:
    """
    Resolve an interviewer identifier to a user UUID.

    Accepts multiple formats:
    - UUID string (validated against DB)
    - Email address (exact, case-insensitive)
    - Full or partial name (case-insensitive)
    - Role (only if it unambiguously resolves to a single user)

    Args:
        db (Session): SQLAlchemy database session.
        identifier (str): Interviewer identifier (UUID, email, name, or role).

    Returns:
        uuid.UUID: Resolved user ID.

    Raises:
        ValueError: If identifier cannot be resolved or is ambiguous.
    """
    # Try UUID
    if is_valid_uuid(identifier):
        try:
            user_id = to_uuid(identifier)
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError(f"No user found with id '{identifier}'.")
            return user_id
        except ValueError as e:
            raise ValueError(str(e))

    # Try email (exact, case-insensitive)
    user = db.query(User).filter(User.email.ilike(identifier)).first()
    if user:
        return user.id  # type: ignore

    # Try name (partial match, case-insensitive)
    user = db.query(User).filter(User.name.ilike(f"%{identifier}%")).first()
    if user:
        return user.id  # type: ignore

    # Try role (accept only if it unambiguously resolves to one user)
    users_by_role = db.query(User).filter(User.role.ilike(f"%{identifier}%")).all()
    if len(users_by_role) == 1:
        return users_by_role[0].id  # type: ignore
    elif len(users_by_role) > 1:
        ids = [str(u.id) for u in users_by_role]
        raise ValueError(
            f"The role '{identifier}' matched multiple users: {ids}. "
            "Please provide a specific user email or UUID."
        )

    # Could not resolve
    raise ValueError(
        f"Could not resolve interviewer identifier '{identifier}' to a user. "
        "Provide a UUID, email, full name, or an unambiguous role."
    )


