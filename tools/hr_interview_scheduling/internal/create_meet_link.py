from datetime import timedelta
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from pydantic.v1.datetime_parse import parse_datetime
import os


def create_meet_link(start_time: str) -> dict:
    """
    Generate a real Google Meet link for interview scheduling.
    Converts natural language datetime strings into real datetime objects,
    creates a Google Calendar event with Google Meet, and returns a real meet link.

    Args:
        start_time (str):
            Natural language start time
            (e.g., "tomorrow 3pm", "next Monday 10am")

    Returns:
        dict:
            Meeting details with:
            - meet_link
            - event_id
            - start_time
            - end_time

        If parsing fails or API fails:
            {"error": error_message}
    """

    try:
        # Convert natural language → datetime
        start_dt = parse_datetime(start_time)
        end_dt = start_dt + timedelta(minutes=30)

        # Load Google OAuth credentials
        # Replace with your actual token handling logic
        creds = Credentials.from_authorized_user_file(
            "credentials/token.json",
            scopes=["https://www.googleapis.com/auth/calendar"]
        )

        service = build("calendar", "v3", credentials=creds)

        # Create calendar event with Google Meet
        event = {
            "summary": "Interview Meeting",
            "description": "Scheduled interview session",
            "start": {
                "dateTime": start_dt.isoformat(),
                "timeZone": "Asia/Karachi"
            },
            "end": {
                "dateTime": end_dt.isoformat(),
                "timeZone": "Asia/Karachi"
            },
            "conferenceData": {
                "createRequest": {
                    "requestId": f"interview-{int(start_dt.timestamp())}",
                    "conferenceSolutionKey": {
                        "type": "hangoutsMeet"
                    }
                }
            }
        }

        created_event = service.events().insert(
            calendarId="primary",
            body=event,
            conferenceDataVersion=1
        ).execute()

        meet_link = created_event.get(
            "hangoutLink"
        ) or created_event.get(
            "conferenceData", {}
        ).get(
            "entryPoints", [{}]
        )[0].get("uri")

        return {
            "meet_link": meet_link,
            "event_id": created_event["id"],
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat()
        }

    except ValueError as e:
        return {"error": str(e)}

    except Exception as e:
        return {"error": f"Google Meet creation failed: {str(e)}"}