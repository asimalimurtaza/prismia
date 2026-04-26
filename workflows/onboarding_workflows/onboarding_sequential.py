from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from tools.hr_onboarding.onboarding_tools import (
    fetch_hired_employees,
    create_onboarding_record,
    assign_department_resources,
    send_welcome_email,
)

tools = [
    fetch_hired_employees,
    create_onboarding_record,
    assign_department_resources,
    send_welcome_email,
]

class OnboardingWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    employee_id: str       # passed in at runtime

def fetch_employee_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    fetch_hired_employees.invoke({})
    return state

def create_record_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    create_onboarding_record.invoke({"employee_id": state["employee_id"]})
    return state

def assign_resources_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    assign_department_resources.invoke({"employee_id": state["employee_id"]})
    return state

def send_email_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    send_welcome_email.invoke({"employee_id": state["employee_id"]})
    return state

graph = StateGraph(OnboardingWorkflowState)
graph.add_node("fetch_employee", fetch_employee_node)
graph.add_node("create_record", create_record_node)
graph.add_node("assign_resources", assign_resources_node)
graph.add_node("send_email", send_email_node)

graph.set_entry_point("fetch_employee")
graph.add_edge("fetch_employee", "create_record")
graph.add_edge("create_record", "assign_resources")
graph.add_edge("assign_resources", "send_email")

onboarding_sequential_app = graph.compile()