from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from tools.hr_interview_scheduling.interview_scheduling_tools import (
    fetch_candidates_status,
    select_top_candidates,
    create_interview_meet_link,
    schedule_interviews,
    send_interview_emails
)

tools = [
    fetch_candidates_status,
    select_top_candidates,
    create_interview_meet_link,
    schedule_interviews,
    send_interview_emails
]

class InterviewWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    job_role: str

def fetch_candidates_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    fetch_candidates_status.invoke((state["job_role"]))
    return state

def select_top_candidates_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    select_top_candidates.invoke(())
    return state

def create_meet_link_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    create_interview_meet_link.invoke(())
    return state

def schedule_interviews_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    schedule_interviews.invoke(())
    return state

def send_interview_emails_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    send_interview_emails.invoke(())
    return state

graph = StateGraph(InterviewWorkflowState)
graph.add_node("fetch_candidates", fetch_candidates_node)
graph.add_node("select_top_candidates", select_top_candidates_node)
graph.add_node("create_meet_link", create_meet_link_node)
graph.add_node("schedule_interviews", schedule_interviews_node)
graph.add_node("send_emails", send_interview_emails_node)

graph.set_entry_point("fetch_candidates")
graph.add_edge("fetch_candidates", "select_top_candidates")
graph.add_edge("select_top_candidates", "create_meet_link")
graph.add_edge("create_meet_link", "schedule_interviews")
graph.add_edge("schedule_interviews", "send_emails")

interview_workflow_sequential_app = graph.compile()
