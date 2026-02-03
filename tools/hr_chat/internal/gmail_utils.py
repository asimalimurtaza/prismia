# internal/gmail_utils.py
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

def gmail_search(creds: Credentials, query: str):
    service = build("gmail", "v1", credentials=creds)
    results = service.users().messages().list(userId="me", q=query).execute()
    return results.get("messages", [])
