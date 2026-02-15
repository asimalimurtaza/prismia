from tools.hr_chat.internal.attachment_utils import extract_attachments
from tools.hr_chat.internal.gmail_utils import gmail_search, load_gmail_creds, build_gmail_service, get_sender_email
from tools.hr_chat.internal.storage_local_utils import save_to_local
from tools.hr_chat.internal.resume_db_utils import save_resume_metadata
from tools.hr_chat.internal.events_utils import publish_resume_event
from pathlib import Path
from databases.mongo_db import db
import os

scopes = ["https://www.googleapis.com/auth/gmail.readonly"]
token_path = Path("token.json")

def fetch_resumes(query: str) -> list:
    """
    Fetches resumes from Gmail based on a query and stores them locally.
    Args:
        query (str): The Gmail search query to find relevant emails.
    Returns:
        List of stored resume metadata records.
    """
    creds = load_gmail_creds(scopes, token_path)
    #create Gmail service
    service = build_gmail_service(creds)
    # now you can run Gmail queries
    messages = gmail_search(service, query)
    print(messages)
    stored_records = []

    for msg in messages:
        sender = get_sender_email(service, msg["id"])
        attachments = extract_attachments(service, msg["id"])
        for file in attachments:
            local_path = save_to_local(file["filename"], file["data"])
            record = save_resume_metadata(
                db=db,
                file_path=local_path,
                filename=file["filename"],
                email=sender or "unknown"
            )
            # publish_resume_event(record)
            stored_records.append(record)

    return stored_records