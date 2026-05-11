"""
tools/hr_resume_screening/fetch_forms_tool.py

Fetches resume file uploads submitted via Google Forms.
Strategy:
  1. Read the linked Google Sheet (Forms responses) to get the latest unprocessed row.
  2. Extract the file URL (Google Drive link) from the response.
  3. Download the file bytes via the Drive API.

Environment variables required (in addition to OAuth creds):
  FORMS_SHEET_ID  – Google Sheets ID for the Form responses spreadsheet
  FORMS_FILE_COL  – Column letter (e.g. "C") containing the Drive file URL
  FORMS_EMAIL_COL – Column letter (e.g. "B") containing the applicant email
  FORMS_PROCESSED_COL – Column letter (e.g. "D") to mark a row as processed
"""

import os
import io
import logging
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

logger = logging.getLogger(__name__)

SCOPES_FORMS = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]
CLIENT_SECRET_FILE = "client_secret.json"
TOKEN_FILE_FORMS = "token_forms.json"

SHEET_ID = os.getenv("FORMS_SHEET_ID", "")
FILE_COL = os.getenv("FORMS_FILE_COL", "C")
EMAIL_COL = os.getenv("FORMS_EMAIL_COL", "B")
PROCESSED_COL = os.getenv("FORMS_PROCESSED_COL", "D")
SHEET_NAME = os.getenv("FORMS_SHEET_NAME", "Form Responses 1")


def _col_letter_to_index(col: str) -> int:
    """Convert column letter to 0-based index (A=0, B=1, ...)."""
    return ord(col.upper()) - ord("A")


def _get_creds():
    creds: Optional[Credentials] = None
    if Path(TOKEN_FILE_FORMS).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE_FORMS, SCOPES_FORMS)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES_FORMS)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE_FORMS, "w") as f:
            f.write(creds.to_json())
    return creds


def _extract_drive_file_id(url: str) -> str:
    """Parse a Google Drive share URL to extract the file ID."""
    # Handles formats:
    #   https://drive.google.com/open?id=FILE_ID
    #   https://drive.google.com/file/d/FILE_ID/view
    if "id=" in url:
        return url.split("id=")[1].split("&")[0]
    if "/d/" in url:
        return url.split("/d/")[1].split("/")[0]
    raise ValueError(f"Cannot extract file ID from URL: {url}")


def fetch_latest_resume_from_forms() -> dict:
    """
    Read the Google Sheet linked to a Form, find the first unprocessed row,
    download the uploaded resume from Drive, and mark the row as processed.

    Returns:
        {
            "file_bytes": bytes,
            "file_name": str,
            "sender_email": str,
        }

    Raises:
        ValueError: if no unprocessed submissions are found.
    """
    if not SHEET_ID:
        raise EnvironmentError("FORMS_SHEET_ID environment variable is not set.")

    creds = _get_creds()
    sheets_service = build("sheets", "v4", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    logger.info("[fetch_forms_tool] Reading Google Sheet responses...")

    # Read all rows
    range_name = f"{SHEET_NAME}!A:Z"
    result = sheets_service.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range=range_name,
    ).execute()
    rows = result.get("values", [])

    if len(rows) < 2:
        raise ValueError("No form responses found in the sheet.")

    email_idx = _col_letter_to_index(EMAIL_COL)
    file_idx = _col_letter_to_index(FILE_COL)
    proc_idx = _col_letter_to_index(PROCESSED_COL)

    # Find first unprocessed row (skip header row 0)
    for row_num, row in enumerate(rows[1:], start=2):
        # Pad row to required length
        row = list(row) + [""] * (max(email_idx, file_idx, proc_idx) + 1 - len(row))
        processed = row[proc_idx].strip().lower() if proc_idx < len(row) else ""
        if processed == "done":
            continue

        sender_email = row[email_idx].strip() if email_idx < len(row) else ""
        file_url = row[file_idx].strip() if file_idx < len(row) else ""

        if not file_url:
            logger.warning(f"[fetch_forms_tool] Row {row_num} has no file URL, skipping.")
            continue

        logger.info(f"[fetch_forms_tool] Processing row {row_num} from {sender_email}")

        file_id = _extract_drive_file_id(file_url)

        # Get file metadata
        meta = drive_service.files().get(fileId=file_id, fields="name,mimeType").execute()
        file_name = meta.get("name", "resume.pdf")
        mime_type = meta.get("mimeType", "application/pdf")

        # Download file content
        request = drive_service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        file_bytes = buffer.getvalue()

        # Mark row as processed
        proc_col_range = f"{SHEET_NAME}!{PROCESSED_COL}{row_num}"
        sheets_service.spreadsheets().values().update(
            spreadsheetId=SHEET_ID,
            range=proc_col_range,
            valueInputOption="RAW",
            body={"values": [["done"]]},
        ).execute()

        logger.info(f"[fetch_forms_tool] Downloaded '{file_name}' ({len(file_bytes)} bytes)")
        return {
            "file_bytes": file_bytes,
            "file_name": file_name,
            "sender_email": sender_email,
        }

    raise ValueError("No unprocessed form submissions with file uploads found.")
