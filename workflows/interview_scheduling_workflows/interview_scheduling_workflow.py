import os
from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from tools.hr_interview_scheduling.interview_scheduling_tools import (
    fetch_candidates_status,
    schedule_interviews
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
    schedule_interviews,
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
    You are an Interview Scheduling Agent.

    Your job is to complete interview scheduling automatically.

    When a shortlisted candidate is detected, you MUST perform:

    STEP 1:
    Schedule interviews using schedule_interviews

    Rules:

    1. Complete scheduling automatically
    2. Use tools in correct sequence
    4. Do NOT send emails here
    5. Email sending is handled separately by email worker
    6. Return final scheduling summary

    This is an automated trigger workflow.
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