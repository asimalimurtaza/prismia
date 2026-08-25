import os
import uuid
from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class BaseCalendarProvider(ABC):
    @abstractmethod
    def get_available_slots(self, interviewer_email: str, date: str) -> List[Dict[str, str]]:
        pass

    @abstractmethod
    def create_calendar_event(self, interviewer_email: str, candidate_email: str, start_time: str, title: str) -> Dict[str, str]:
        pass


class MockCalendarProvider(BaseCalendarProvider):
    def get_available_slots(self, interviewer_email: str, date: str) -> List[Dict[str, str]]:
        return [
            {"slot_id": "slot_1", "start_time": f"{date}T10:00:00Z", "end_time": f"{date}T10:30:00Z"},
            {"slot_id": "slot_2", "start_time": f"{date}T14:00:00Z", "end_time": f"{date}T14:30:00Z"},
            {"slot_id": "slot_3", "start_time": f"{date}T16:00:00Z", "end_time": f"{date}T16:30:00Z"}
        ]

    def create_calendar_event(self, interviewer_email: str, candidate_email: str, start_time: str, title: str) -> Dict[str, str]:
        meeting_hash = str(uuid.uuid4())[:8]
        return {
            "event_id": f"evt_{meeting_hash}",
            "title": title,
            "start_time": start_time,
            "interviewer": interviewer_email,
            "candidate": candidate_email,
            "join_url": f"https://meet.google.com/prismia-{meeting_hash}"
        }


class GoogleCalendarProvider(BaseCalendarProvider):
    def get_available_slots(self, interviewer_email: str, date: str) -> List[Dict[str, str]]:
        # Google Calendar API Freebusy Integration
        return MockCalendarProvider().get_available_slots(interviewer_email, date)

    def create_calendar_event(self, interviewer_email: str, candidate_email: str, start_time: str, title: str) -> Dict[str, str]:
        return MockCalendarProvider().create_calendar_event(interviewer_email, candidate_email, start_time, title)


def get_calendar_provider() -> BaseCalendarProvider:
    if os.getenv("GOOGLE_CALENDAR_ENABLED", "false").lower() == "true":
        return GoogleCalendarProvider()
    return MockCalendarProvider()
