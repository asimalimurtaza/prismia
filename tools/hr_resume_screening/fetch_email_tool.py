"""
tools/hr_resume_screening/fetch_email_tool.py

Fetches the latest unread Gmail message that has a PDF/DOCX attachment.
Parses JD_ID from email subject line.
If no JD_ID found → flags as invalid_application.
"""

import os
import re
import base64
import logging
from pathlib import Path
from typing import Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)

SCOPES = os.getenv("SCOPES", "https://www.googleapis.com/auth/gmail.modify").split(",")
CLIENT_SECRET_FILE = "client_secret.json"
TOKEN_FILE = "token.json"
SUPPORTED_MIME = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
}

# JD_ID pattern: JD_ followed by exactly 5 uppercase letters/digits
JD_ID_PATTERN = re.compile(r'\bJD_[A-Z0-9]{5}\b')


def _get_gmail_service():
    creds: Optional[Credentials] = None
    if Path(TOKEN_FILE).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def _get_attachment(service, msg_id: str, attachment_id: str) -> bytes:
    att = (
        service.users()
        .messages()
        .attachments()
        .get(userId="me", messageId=msg_id, id=attachment_id)
        .execute()
    )
    data = att.get("data", "")
    data += "=" * (4 - len(data) % 4)
    return base64.urlsafe_b64decode(data)


def _extract_sender_email(headers: list) -> Optional[str]:
    for h in headers:
        if h["name"].lower() == "from":
            raw = h["value"]
            if "<" in raw:
                return raw.split("<")[1].rstrip(">").strip()
            return raw.strip()
    return None


def _extract_subject(headers: list) -> str:
    for h in headers:
        if h["name"].lower() == "subject":
            return h["value"]
    return ""


def extract_jd_id_from_subject(subject: str) -> Optional[str]:
    """
    Extract JD_ID from email subject line.
    Looks for pattern: JD_XXXXX (5 uppercase letters/digits)
    e.g. "Application JD_X7K2P" → "JD_X7K2P"
         "Applying for JD_A3M9Q - Senior Dev" → "JD_A3M9Q"
         "Hello I want to apply" → None
    """
    match = JD_ID_PATTERN.search(subject.upper())
    return match.group(0) if match else None


def _get_all_parts(payload: dict) -> list:
    """Recursively extract all parts from a message payload."""
    parts = []
    if "parts" in payload:
        for part in payload["parts"]:
            parts.extend(_get_all_parts(part))
    else:
        parts.append(payload)
    return parts


def fetch_latest_resume_from_gmail() -> dict:
    """
    Fetch the most recent unread email with a resume attachment.
    Extracts JD_ID from subject line.

    Returns:
        {
            "file_bytes": bytes,
            "file_name": str,
            "sender_email": str,
            "jd_id": str or None,        ← None means invalid application
            "invalid_application": bool, ← True if no JD_ID in subject
        }
    """
    logger.info("[fetch_email_tool] Connecting to Gmail API...")
    service = _get_gmail_service()

    results = (
        service.users()
        .messages()
        .list(userId="me", q="is:unread has:attachment", maxResults=20)
        .execute()
    )

    messages = results.get("messages", [])
    if not messages:
        raise ValueError("No unread emails with attachments found.")

    for msg_meta in messages:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=msg_meta["id"], format="full")
            .execute()
        )

        payload = msg.get("payload", {})
        headers = payload.get("headers", [])
        sender = _extract_sender_email(headers)
        subject = _extract_subject(headers)
        all_parts = _get_all_parts(payload)

        # Extract JD_ID from subject
        jd_id = extract_jd_id_from_subject(subject)
        invalid_application = jd_id is None

        if invalid_application:
            logger.warning(
                f"[fetch_email_tool] No JD_ID found in subject: '{subject}' "
                f"from {sender} → will be marked as invalid_application"
            )

        for part in all_parts:
            mime_type = part.get("mimeType", "")
            filename = part.get("filename", "")
            body = part.get("body", {})
            attachment_id = body.get("attachmentId")

            if mime_type in SUPPORTED_MIME and attachment_id:
                logger.info(
                    f"[fetch_email_tool] Found '{filename}' from {sender} | "
                    f"subject='{subject}' | jd_id={jd_id}"
                )
                file_bytes = _get_attachment(service, msg_meta["id"], attachment_id)

                # Mark as read
                service.users().messages().modify(
                    userId="me",
                    id=msg_meta["id"],
                    body={"removeLabelIds": ["UNREAD"]},
                ).execute()

                return {
                    "file_bytes": file_bytes,
                    "file_name": filename or f"resume{SUPPORTED_MIME[mime_type]}",
                    "sender_email": sender or "",
                    "jd_id": jd_id,
                    "invalid_application": invalid_application,
                }

    raise ValueError("No unread emails with PDF/DOCX resume attachments found.")