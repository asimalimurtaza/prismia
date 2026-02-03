from google_auth_httplib2 import Request
from tools.hr_chat.internal.attachment_utils import extract_attachments
from tools.hr_chat.internal.gmail_utils import gmail_search
from tools.hr_chat.internal.storage_local import save_to_local
from tools.hr_chat.internal.db_utils import save_resume_metadata
from tools.hr_chat.internal.events import publish_resume_event
from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from databases.mongo_db import db

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def load_gmail_creds():
    token_path = Path("token.json")

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret.json", SCOPES
            )
            creds = flow.run_local_server(port=8080)

        # Save the refreshed or newly created token
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return creds

def fetch_resumes(query: str) -> list:
    """
    Fetches resumes from Gmail based on a query and stores them locally.
    Args:
        query (str): The Gmail search query to find relevant emails.
    Returns:
        List of stored resume metadata records.
    """
    creds = load_gmail_creds()
    # now you can run Gmail queries
    messages = gmail_search(creds, query)
    print(messages)
    stored_records = []

    for msg in messages:
        attachments = extract_attachments(creds, msg["id"])
        for file in attachments:
            local_path = save_to_local(file["filename"], file["data"])
            record = save_resume_metadata(
                db=db,
                file_path=local_path,
                filename=file["filename"],
                email="unknown"  # you can extract from Gmail headers later
            )
            publish_resume_event(record)
            stored_records.append(record)

    return stored_records