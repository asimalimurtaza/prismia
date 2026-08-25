from abc import ABC, abstractmethod
from typing import List, Dict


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
            {"start_time": f"{date}T10:00:00Z", "end_time": f"{date}T10:30:00Z"},
            {"start_time": f"{date}T14:00:00Z", "end_time": f"{date}T14:30:00Z"}
        ]

    def create_calendar_event(self, interviewer_email: str, candidate_email: str, start_time: str, title: str) -> Dict[str, str]:
        return {
            "event_id": "mock_evt_12345",
            "title": title,
            "start_time": start_time,
            "join_url": "https://meet.google.com/mock-prismia-interview"
        }


def get_calendar_provider() -> BaseCalendarProvider:
    return MockCalendarProvider()
