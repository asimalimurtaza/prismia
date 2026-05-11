import os
from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from stores.memory_store import MEMORY
from tools.hr_onboarding.onboarding_tools import (
    fetch_hired_employees,
    create_employee_onboarding_record,
    setup_accounts_and_access,
    assign_equipment,
    schedule_training_and_orientation,
    assign_initial_tasks,
    request_documents_from_candidate,
    track_onboarding_progress,
    complete_onboarding_and_send_email,
    send_rejection_emails,
)

MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL env var is not set.")


tools = [
    fetch_hired_employees,
    create_employee_onboarding_record,
    setup_accounts_and_access,
    assign_equipment,
    schedule_training_and_orientation,
    assign_initial_tasks,
    request_documents_from_candidate,
    track_onboarding_progress,
    complete_onboarding_and_send_email,
    send_rejection_emails,
]



modelGROQ = ChatGroq(model=MODEL, temperature=0.1).bind_tools(tools)


class OnboardingWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]


def onboarding_agent_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    session_id = state["session_id"]
    history = MEMORY.get(session_id, [])

    system_prompt = SystemMessage(content="""
You are a fully autonomous Employee Onboarding Agent for Prismia HR.
You run without any human intervention.

PHASE 1 — Run immediately when triggered:
Step 1. track_onboarding_progress        → check what is already done
Step 2. create_employee_onboarding_record → create DB record if not exists
Step 3. setup_accounts_and_access         → Google, Slack, GitHub, Jira
Step 4. assign_equipment                  → based on job role
Step 5. schedule_training_and_orientation → orientation and training plan
Step 6. assign_initial_tasks              → first week tasks based on role
Step 7. request_documents_from_candidate  → send email then STOP and wait
Step 8. send_rejection_emails             → notify all rejected candidates

PHASE 2 — Only when documents_submitted_by_candidate = True:
Step 9. complete_onboarding_and_send_email → verify all done, send welcome email

RULES:
- Always check track_onboarding_progress first
- Skip steps that are already done
- Never send welcome email in Phase 1
- Welcome email only after candidate submits documents
- Always send rejection emails in Phase 1
- If a step fails report clearly and continue with next step
""")

    messages = [system_prompt] + list(history) + list(state["messages"])
    response = modelGROQ.invoke(messages)

    MEMORY.setdefault(session_id, [])
    MEMORY[session_id].append(
        {"role": "user", "content": state["messages"][-1].content}
    )
    MEMORY[session_id].append(
        {"role": "assistant", "content": response.content}
    )

    return {
        "session_id": session_id,
        "messages": list(state["messages"]) + [response],
    }


def should_continue(state: OnboardingWorkflowState):
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "use_tool"
    return "end"


def persist_memory(state: OnboardingWorkflowState):
    return state


graph = StateGraph(OnboardingWorkflowState)
graph.add_node("agent", onboarding_agent_node)
graph.add_node("tools", ToolNode(tools))
graph.add_node("persist", persist_memory)

graph.set_entry_point("agent")
graph.add_conditional_edges(
    "agent",
    should_continue,
    {"use_tool": "tools", "end": "persist"},
)
graph.add_edge("tools", "agent")

onboarding_workflow_app = graph.compile()