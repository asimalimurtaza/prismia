import os
from typing import TypedDict, Sequence, Annotated

from langchain_core.messages import (
    BaseMessage,
    AIMessage,
    ToolMessage,
    SystemMessage,
)
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from tools.hr_interview_scheduling.interview_scheduling_tools import (
    send_interview_emails
)

from stores.memory_store import MEMORY


MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL is not set.")


tools = [
    send_interview_emails
]


modelGROQ = ChatGroq(
    model=MODEL,
    temperature=0,
    max_tokens=1024
).bind_tools(tools)


class EmailWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]


def email_agent_node(state: EmailWorkflowState) -> EmailWorkflowState:
    session_id = state["session_id"]
    history = MEMORY.get(session_id, [])

    system_prompt = SystemMessage(
        content="""
You are an Interview Email Agent.

Your job is to complete interview email sending automatically.

When pending interview emails are detected, you MUST perform:

STEP 1:
Send interview invitation emails using send_interview_emails

Rules:

1. Complete email sending automatically
2. Use send_interview_emails tool only
3. Do not call scheduling tools
4. Return final completion summary

This is an automated trigger workflow.
"""
    )

    messages = [system_prompt] + history + list(state["messages"])

    last_message = state["messages"][-1] if state["messages"] else None

    if isinstance(last_message, ToolMessage):
        model = ChatGroq(
            model=MODEL,
            temperature=0,
            max_tokens=1024
        )
    else:
        model = modelGROQ

    response = model.invoke(messages)

    MEMORY.setdefault(session_id, [])
    MEMORY[session_id].append(state["messages"][-1])
    MEMORY[session_id].append(response)

    return {
        "session_id": session_id,
        "messages": list(state["messages"]) + [response]
    }


def should_continue(state: EmailWorkflowState):
    last = state["messages"][-1]

    if isinstance(last, AIMessage) and last.tool_calls:
        return "use_tool"

    return "end"


def persist_memory(state: EmailWorkflowState):
    return state


graph = StateGraph(EmailWorkflowState)

graph.add_node("agent", email_agent_node)
graph.add_node("tools", ToolNode(tools))
graph.add_node("persist", persist_memory)

graph.set_entry_point("agent")

graph.add_conditional_edges(
    "agent",
    should_continue,
    {
        "use_tool": "tools",
        "end": "persist"
    }
)

graph.add_edge("tools", "agent")

email_workflow_app = graph.compile()