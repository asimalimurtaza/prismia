from tools.hr_chat.internal.resume_screening.resume_gmail_utils import gmail_search, load_gmail_creds, build_gmail_service, get_sender_email, extract_attachments
from tools.hr_chat.internal.resume_screening.resume_database_utils import save_resume_metadata, save_to_local
from pathlib import Path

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

    # Load Gmail credentials
    creds = load_gmail_creds(scopes, token_path)
    #create Gmail service
    service = build_gmail_service(creds)
    # now you can run Gmail queries
    messages = gmail_search(service, query)
    print(messages)
    stored_records = []

    # Process each message, extract attachments, save locally, and store metadata in DB
    for msg in messages:
        sender = get_sender_email(service, msg["id"])
        attachments = extract_attachments(service, msg["id"])
        for file in attachments:

            # Save file locally and get the path
            local_path = save_to_local(file["filename"], file["data"])
            # Save metadata to DB and get the record
            record = save_resume_metadata(
                file_path=local_path,
                filename=file["filename"],
                email=sender or "unknown"
            )
            # publish_resume_event(record)
            stored_records.append(record)

    return stored_records