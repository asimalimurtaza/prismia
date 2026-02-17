"""
UUID validation utilities for interview scheduling.
"""
import uuid


def is_valid_uuid(val: str) -> bool:
    """
    Check if a string is a valid UUID.

    Args:
        val (str): String to validate as UUID.

    Returns:
        bool: True if valid UUID, False otherwise.
    """
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, TypeError):
        return False


def to_uuid(val: str) -> uuid.UUID:
    """
    Convert a string to a UUID object.

    Args:
        val (str): UUID string.

    Returns:
        uuid.UUID: UUID object.

    Raises:
        ValueError: If string is not a valid UUID.
    """
    if not is_valid_uuid(val):
        raise ValueError(f"'{val}' is not a valid UUID.")
    return uuid.UUID(str(val))

