"""
tools/hr_resume_screening/file_upload_tool.py

Handles direct file upload input (local path or raw bytes).
Supports PDF and DOCX formats.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc"}


def fetch_from_file_upload(file_path: str = None, file_bytes: bytes = None,
                           file_name: str = None, sender_email: str = "") -> dict:
    """
    Load a resume from a local file path or raw bytes.

    Args:
        file_path:    Absolute or relative path to the resume file.
        file_bytes:   Raw file bytes (alternative to file_path).
        file_name:    Filename (required when file_bytes is passed).
        sender_email: Applicant's email (optional metadata).

    Returns:
        {
            "file_bytes": bytes,
            "file_name": str,
            "sender_email": str,
        }

    Raises:
        ValueError: on unsupported format or missing input.
    """
    if file_path:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{path.suffix}'. "
                f"Supported: {SUPPORTED_EXTENSIONS}"
            )
        logger.info(f"[file_upload_tool] Reading file: {path}")
        file_bytes = path.read_bytes()
        file_name = file_name or path.name

    elif file_bytes is not None:
        if not file_name:
            raise ValueError("file_name is required when providing file_bytes directly.")
        ext = Path(file_name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. Supported: {SUPPORTED_EXTENSIONS}"
            )
        logger.info(f"[file_upload_tool] Using provided bytes for '{file_name}'")
    else:
        raise ValueError("Either file_path or file_bytes must be provided.")

    logger.info(f"[file_upload_tool] Loaded '{file_name}' ({len(file_bytes)} bytes)")
    return {
        "file_bytes": file_bytes,
        "file_name": file_name,
        "sender_email": sender_email,
    }
