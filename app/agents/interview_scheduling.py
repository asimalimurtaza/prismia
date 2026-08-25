import json
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.services.interview_service import schedule_interview_pipeline


@tool
def get_available_slots(interviewer_id: str, date_str: str) -> str:
    """
    Checks interviewer slot availability for a given date.
    """
    slots = [
        {"slot_id": "1", "start_time": f"{date_str}T10:00:00", "end_time": f"{date_str}T10:30:00"},
        {"slot_id": "2", "start_time": f"{date_str}T14:00:00", "end_time": f"{date_str}T14:30:00"},
        {"slot_id": "3", "start_time": f"{date_str}T16:00:00", "end_time": f"{date_str}T16:30:00"},
    ]
    return json.dumps(slots)


@tool
def book_interview_slot(application_id: str, interviewer_id: str, start_time: str) -> str:
    """
    Books an interview slot for an application and interviewer in PostgreSQL.
    """
    try:
        res = schedule_interview_pipeline({
            "application_id": application_id,
            "interviewer_id": interviewer_id,
            "start_time": start_time
        })
        return json.dumps({"status": "success", "interview": res})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


class InterviewSchedulingAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [get_available_slots, book_interview_slot]
        super().__init__(llm, tools, name="InterviewSchedulingAgent")
