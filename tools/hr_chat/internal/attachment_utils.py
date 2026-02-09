# internal/attachment_utils.py
import base64
from googleapiclient.discovery import build

# Function to extract attachments from a Gmail message
def extract_attachments(creds, message_id):
    service = build("gmail", "v1", credentials=creds)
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
