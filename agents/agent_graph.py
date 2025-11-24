from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, BaseMessage, AIMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from tools.tools import post_job_on_indeed, shortlist_candidates, schedule_interview
import os
import dotenv

dotenv.load_dotenv()
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is not set.")

llm = ChatGroq(
    model_name="llama-3.3-70b-versatile",
    temperature=0.2,
    api_key=api_key
)

# LangChain Tools
langchain_tools = [
    post_job_on_indeed,
    shortlist_candidates,
    schedule_interview,
]

# --- AgentState Definition ---
class AgentState(TypedDict):
    messages: List[BaseMessage]
    allowed_tools: List[str]
    tools_done: bool

# --- ReAct Agent Graph with Tool Interruption ---
base_agent_graph = create_react_agent(
    llm, langchain_tools
)

# --- Summarizer Node ---
def summarizer_node(state: AgentState) -> AgentState:
    """
    This node forces the LLM to summarize after tool executions.
    """
    messages = state["messages"]
    summarization_prompt = HumanMessage(
        content="You have now executed the requested tasks. Summarize the results and end the conversation."
    )
    summarization_input = messages + [summarization_prompt]

    # Simple LLM call to summarize
    summary_response = llm.invoke(summarization_input)

    # Append summary to conversation history
    return {
        "messages": messages + [summary_response],
        "allowed_tools": state["allowed_tools"],
        "tools_done": True  # Signal end of flow
    }

# --- Tool Call Interceptor Node ---
def tool_call_interceptor(state: AgentState) -> AgentState:
    """
    Intercepts tool calls planned by the agent and only executes allowed tools.
    """
    latest_message = state["messages"][-1]

    if isinstance(latest_message, AIMessage) and hasattr(latest_message, "tool_calls"):
        planned_tool_calls = latest_message.tool_calls
        approved_tool_messages = []

        for tool_call in planned_tool_calls:
            tool_name = tool_call["name"]
            args = tool_call["args"]

            if tool_name in state["allowed_tools"]:
                # Execute the tool function manually
                if tool_name == "post_job_on_indeed":
                    result = post_job_on_indeed(**args)
                elif tool_name == "schedule_interview":
                    result = schedule_interview(**args)
                elif tool_name == "shortlist_candidates":
                    result = shortlist_candidates(**args)
                else:
                    result = f"Unknown tool: {tool_name}"

                approved_tool_messages.append(
                    ToolMessage(content=result, name=tool_name, tool_call_id=tool_call["id"])
                )
            else:
                print(f"❌ Skipped unauthorized tool call: {tool_name}")

        # Update conversation history with executed tool results
        return {
            "messages": state["messages"] + approved_tool_messages,
            "allowed_tools": state["allowed_tools"],
            "tools_done": True  # After tool execution, mark as done
        }

    # No tool calls detected, proceed without changes
    return state

# --- LangGraph Composition ---
graph = StateGraph(AgentState)

# Add nodes
graph.add_node("agent", base_agent_graph)
graph.add_node("tool_interceptor", tool_call_interceptor)
graph.add_node("summarizer", summarizer_node)

# Entry point
graph.set_entry_point("agent")

# Edges
graph.add_edge("agent", "tool_interceptor")

# Decide whether to end or summarize after tool execution
def decide_after_tool(state: AgentState) -> str:
    if state.get("tools_done"):
        return "summarizer"
    return "agent"

graph.add_conditional_edges("tool_interceptor", decide_after_tool, {
    "summarizer": "summarizer",
    "agent": "agent"
})

# Summarizer always ends
graph.add_edge("summarizer", END)

# Compile
hr_agent_graph = graph.compile()
