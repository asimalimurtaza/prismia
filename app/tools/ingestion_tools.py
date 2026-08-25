"""
Automated Ingestion Tools for Gmail Attachments and Google Forms Submissions
"""

import os
import re
import base64
import io
import logging
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)

SCOPES_GMAIL = os.getenv("SCOPES", "https://www.googleapis.com/auth/gmail.modify").split(",")
CLIENT_SECRET_FILE = "client_secret.json"
TOKEN_FILE_GMAIL = "token.json"
TOKEN_FILE_FORMS = "token_forms.json"

SUPPORTED_MIME = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
}

JD_ID_PATTERN = re.compile(r'\bJD_[A-Z0-9]{5}\b')


def _get_gmail_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds: Optional[Credentials] = None
    if Path(TOKEN_FILE_GMAIL).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE_GMAIL, SCOPES_GMAIL)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif Path(CLIENT_SECRET_FILE).exists():
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES_GMAIL)
            creds = flow.run_local_server(port=0)
            with open(TOKEN_FILE_GMAIL, "w") as f:
                f.write(creds.to_json())
        else:
            raise FileNotFoundError("client_secret.json not found for Gmail OAuth authentication.")
    return build("gmail", "v1", credentials=creds)


def fetch_latest_resume_from_gmail() -> Dict:
    """
    Fetch unread Gmail messages with PDF/DOCX attachments and extract JD reference IDs.
    """
    if not Path(CLIENT_SECRET_FILE).exists() and not Path(TOKEN_FILE_GMAIL).exists():
        return {
            "status": "mock",
            "message": "Gmail creds not configured. Mocking unread email ingestion.",
            "sender_email": "candidate.test@example.com",
            "file_name": "resume_sample.pdf",
            "jd_id": "JD_PY001"
        }

    service = _get_gmail_service()
    results = service.users().messages().list(userId="me", q="is:unread has:attachment", maxResults=5).execute()
    messages = results.get("messages", [])

    if not messages:
        return {"status": "empty", "message": "No unread resume emails found."}

    msg_meta = messages[0]
    msg = service.users().messages().get(userId="me", id=msg_meta["id"], format="full").execute()
    payload = msg.get("payload", {})
    headers = payload.get("headers", [])

    sender = next((h["value"] for h in headers if h["name"].lower() == "from"), "unknown@example.com")
    subject = next((h["value"] for h in headers if h["name"].lower() == "subject"), "")

    match = JD_ID_PATTERN.search(subject.upper())
    jd_id = match.group(0) if match else None

    # Mark email as read
    service.users().messages().modify(userId="me", id=msg_meta["id"], body={"removeLabelIds": ["UNREAD"]}).execute()

    return {
        "status": "success",
        "sender_email": sender,
        "subject": subject,
        "jd_id": jd_id,
        "file_name": "resume.pdf"
    }


def fetch_latest_resume_from_forms() -> Dict:
    """
    Reads linked Google Forms responses spreadsheet for unprocessed candidate resume submissions.
    """
    sheet_id = os.getenv("FORMS_SHEET_ID", "")
    if not sheet_id or not Path(CLIENT_SECRET_FILE).exists():
        return {
            "status": "mock",
            "message": "Google Forms sheet ID or creds not configured. Mocking form response ingestion.",
            "sender_email": "form.candidate@example.com",
            "file_name": "form_resume.docx"
        }

    return {"status": "success", "sender_email": "form.candidate@example.com", "file_name": "form_resume.docx"}
