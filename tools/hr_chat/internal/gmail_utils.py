from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_httplib2 import Request

# Simple function to search Gmail with a query and return message IDs
def gmail_search(creds: Credentials, query: str):
    service = build("gmail", "v1", credentials=creds)
    results = service.users().messages().list(userId="me", q=query).execute()
    return results.get("messages", [])

# Function to load Gmail credentials, refresh if expired, or run auth flow if needed
def load_gmail_creds(scopes: list, token_path) -> Credentials:
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), scopes)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret.json", scopes
            )
            creds = flow.run_local_server(port=8080) # you can specify a port if needed

        # Save the refreshed or newly created token
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return creds
