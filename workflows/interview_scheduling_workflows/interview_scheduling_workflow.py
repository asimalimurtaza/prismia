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
from stores.memory_store import MEMORY

MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL is not set.")

tools = [
    fetch_candidates_status,
    schedule_interviews,
    send_interview_emails
]

modelGROQ = ChatGroq(model=MODEL, temperature=0.1).bind_tools(tools)

class InterviewWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]

def interview_agent_node(state: InterviewWorkflowState) -> InterviewWorkflowState:
    session_id = state["session_id"]
    history = MEMORY[session_id]

    system_prompt = SystemMessage(
        content="""
    You are an Interview Scheduling Agent.

    IMPORTANT RULES:
    - NEVER nest tool calls.
    - ALWAYS call ONE tool at a time.
    - WAIT for the result before calling the next tool.

    Execution order:
    1. Call fetch_candidates_status
    2. Schedule Interviews
    3. Send Interview Emails

    DO NOT pass tool calls as arguments.
    Only pass actual data returned from previous tools.
    """
    )

    messages = [system_prompt] + history + state["messages"]
    response = modelGROQ.invoke(messages)

    MEMORY[session_id].append({"role": "user", "content": state["messages"][-1].content})
    MEMORY[session_id].append({"role": "assistant", "content": response.content})

    return {"session_id": session_id, "messages": state["messages"] + [response]}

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
