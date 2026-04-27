import os
from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from tools.hr_onboarding.onboarding_tools import (
    fetch_hired_employees,
    create_onboarding_record,
    assign_department_resources,
    send_welcome_email,
)
from stores.memory_store import MEMORY

MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL is not set.")

tools = [
    fetch_hired_employees,
    create_onboarding_record,
    assign_department_resources,
    send_welcome_email,
]

modelGROQ = ChatGroq(model=MODEL, temperature=0.1).bind_tools(tools)

class OnboardingWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]

def onboarding_agent_node(state: OnboardingWorkflowState) -> OnboardingWorkflowState:
    session_id = state["session_id"]
    history = MEMORY[session_id]

    system_prompt = SystemMessage(content="""
You are an Employee Onboarding Agent.
Your job is to:
1) Fetch hired employees ready for onboarding
2) Create an onboarding record for each employee
3) Assign department-specific equipment and system access
4) Send a welcome email and mark onboarding complete
Use tools when needed. Always confirm the employee_id before creating records.
""")

    messages = [system_prompt] + history + state["messages"]
    response = modelGROQ.invoke(messages)

    MEMORY[session_id].append({"role": "user", "content": state["messages"][-1].content})
    MEMORY[session_id].append({"role": "assistant", "content": response.content})

    return {"session_id": session_id, "messages": state["messages"] + [response]}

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
    {"use_tool": "tools", "end": "persist"}
)
graph.add_edge("tools", "agent")

onboarding_workflow_app = graph.compile()