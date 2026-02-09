from tools.hr_chat.internal.attachment_utils import extract_attachments
from tools.hr_chat.internal.gmail_utils import gmail_search, load_gmail_creds
from tools.hr_chat.internal.storage_local_utils import save_to_local
from tools.hr_chat.internal.db_utils import save_resume_metadata
from tools.hr_chat.internal.events_utils import publish_resume_event
from pathlib import Path
from databases.mongo_db import db
import os

SCOPE = os.getenv("SCOPES")
SCOPES = [SCOPE]
token_path = Path("token.json")

def fetch_resumes(query: str) -> list:
    """
    Fetches resumes from Gmail based on a query and stores them locally.
    Args:
        query (str): The Gmail search query to find relevant emails.
    Returns:
        List of stored resume metadata records.
    """
    creds = load_gmail_creds(SCOPES, token_path)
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