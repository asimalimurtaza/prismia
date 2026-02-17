"""
Application validation utilities for interview scheduling.
"""
from sqlalchemy.orm import Session
from models.hr_agent_models import Application
from tools.hr_interview_scheduling.internal.uuid_utils import is_valid_uuid, to_uuid
import uuid


def validate_application_exists(db: Session, application_id: str) -> uuid.UUID:
    """
    Validate that an application ID is valid and exists in the database.

    Args:
        db (Session): SQLAlchemy database session.
        application_id (str): Application ID to validate (must be UUID).

    Returns:
        uuid.UUID: Application UUID.

    Raises:
        ValueError: If application ID is invalid or application does not exist.
    """
    # Validate UUID format
    if not is_valid_uuid(application_id):
        raise ValueError(
            f"Invalid application_id '{application_id}'. Must be a valid UUID."
        )

    # Convert to UUID object
    try:
        app_uuid = to_uuid(application_id)
    except ValueError as e:
        raise ValueError(f"Failed to parse application_id: {str(e)}")

    # Check if application exists in DB
    application = db.query(Application).filter(Application.id == app_uuid).first()
    if not application:
        raise ValueError(f"No application found with id '{application_id}'.")

    return app_uuid


def validate_candidate_entry(candidate: dict) -> None:
    """
    Validate that a candidate entry has required fields.

    Args:
        candidate (dict): Candidate dictionary from selected_candidates.

    Raises:
        ValueError: If required fields are missing.
    """
    if not candidate.get("application_id"):
        raise ValueError(
            f"Candidate entry missing 'application_id': {candidate}"
        )

