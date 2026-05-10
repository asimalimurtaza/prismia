import os
from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from tools.hr_interview_scheduling.interview_scheduling_tools import (
    fetch_candidates_status,
    schedule_interviews,
    send_interview_emails
)
from tools.hr_interview_feedback.feedback_tools import (
    submit_feedback,
    get_interview_feedback,
    update_interview_status,
    suggest_interview_decision
)
from stores.memory_store import MEMORY

MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL is not set.")

tools = [
    fetch_candidates_status,
    schedule_interviews,
    send_interview_emails,
    submit_feedback,
    get_interview_feedback,
    update_interview_status,
    suggest_interview_decision
]

modelGROQ = ChatGroq(model=MODEL, temperature=0, max_tokens=1024).bind_tools(tools)

class InterviewWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]


def interview_agent_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    session_id = state["session_id"]
    history = MEMORY.get(session_id, [])

    system_prompt = SystemMessage(
        content="""
    You are an Interview Scheduling and Feedback Agent.

    YOU MUST FOLLOW THESE RULES WITHOUT EXCEPTION:

    1. Call ONLY the ONE tool that matches exactly what the user asked for.
    2. After calling that ONE tool, STOP and return the result to the user.
    3. Do NOT chain tools together automatically.
    4. Do NOT call the next tool unless the user sends a new message asking for it.

    EXACT TOOL MAPPING — follow this strictly:
    - Message contains "fetch candidates" → call fetch_candidates_status with job_title, then STOP
    - Message contains "schedule" → call schedule_interviews with selected_candidates, scheduled_at, and job_title, then STOP
    - Message contains "send email" → call send_interview_emails, then STOP
    - Message contains "suggest decision" → call suggest_interview_decision, then STOP
    - Message contains "submit feedback" → call submit_feedback, then STOP
    - Message contains "get feedback" → call get_interview_feedback, then STOP
    - Message contains "update status" → call update_interview_status, then STOP

    NEVER call more than ONE tool per message.
    NEVER call schedule_interviews after fetch_candidates_status automatically.
    NEVER call send_interview_emails after schedule_interviews automatically.
    WAIT for the user to explicitly request each step.
    """
    )

    # Build messages — history must be BaseMessage objects
    messages = [system_prompt] + history + list(state["messages"])
    # Check if the last message is a ToolMessage; if so, do not bind tools to prevent recursion
    last_message = state["messages"][-1] if state["messages"] else None
    if isinstance(last_message, ToolMessage):
        model = ChatGroq(model=MODEL, temperature=0, max_tokens=1024)
    else:
        model = modelGROQ  # Use the tool-bound model for initial calls

    response = model.invoke(messages)

    # Save to memory as proper BaseMessage objects
    MEMORY.setdefault(session_id, [])
    MEMORY[session_id].append(state["messages"][-1])  # HumanMessage
    MEMORY[session_id].append(response)  # AIMessage (full object)

    return {
        "session_id": session_id,
        "messages": list(state["messages"]) + [response]
    }

def should_continue(state: InterviewWorkflowState):
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "use_tool"
    return "end"

def persist_memory(state: InterviewWorkflowState):
    return state

graph = StateGraph(InterviewWorkflowState)
graph.add_node("agent", interview_agent_node)
graph.add_node("tools", ToolNode(tools))
graph.add_node("persist", persist_memory)

graph.set_entry_point("agent")

graph.add_conditional_edges(
    "agent",
    should_continue,
    {"use_tool": "tools", "end": "persist"}
)

graph.add_edge("tools", "agent")

interview_workflow_app = graph.compile()