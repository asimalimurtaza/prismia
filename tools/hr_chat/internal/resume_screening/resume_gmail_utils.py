from typing import List
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
import base64
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CLIENT_SECRET = BASE_DIR / "client_secret.json"

def load_gmail_creds(scopes: List[str], token_path) -> Credentials:
    creds = None

    # Load token if exists
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), scopes)

    # Refresh or run auth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET), scopes
            )
            creds = flow.run_local_server(port=8080)

        # Save token
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return creds


def build_gmail_service(creds: Credentials):
    return build("gmail", "v1", credentials=creds)


def gmail_search(service, query: str):
    results = service.users().messages().list(
        userId="me",
        q=query
    ).execute()

    return results.get("messages", [])

def get_sender_email(service, msg_id):
    msg = service.users().messages().get(
        userId="me",
        id=msg_id,
        format="metadata",
        metadataHeaders=["From"]
    ).execute()

    headers = msg.get("payload", {}).get("headers", [])
    sender = None

    for h in headers:
        if h["name"].lower() == "from":
            sender = h["value"]
            break

    # Extract clean email (Name <email>)
    import re
    if sender:
        m = re.search(r"<(.+?)>", sender)
        return m.group(1) if m else sender

    return None


# Function to extract attachments from a Gmail message
def extract_attachments(service, message_id):
    msg = service.users().messages().get(userId="me", id=message_id).execute()

    files = []
    for part in msg.get("payload", {}).get("parts", []):
        if part.get("filename"):
            attachment_id = part["body"]["attachmentId"]
            attach = service.users().messages().attachments()\
                .get(userId="me", messageId=message_id, id=attachment_id).execute()

            data = base64.urlsafe_b64decode(attach["data"])
            files.append({
                "filename": part["filename"],
                "data": data
            })
    return files
