from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, BaseMessage, AIMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from tools.tools import post_job_on_indeed, shortlist_candidates, schedule_interview, draft_offer_letter, send_assessment
import os
import dotenv

dotenv.load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is not set.")

llm = ChatGroq(
    model_name="llama-3.3-70b-versatile",
    temperature=0.1,
    api_key=api_key
)

# -------------------------
# Tools
# -------------------------
langchain_tools = [
    post_job_on_indeed,
    shortlist_candidates,
    schedule_interview,
    draft_offer_letter,
    send_assessment,
]

# -------------------------
# Agent State
# -------------------------
class AgentState(TypedDict):
    messages: List[BaseMessage]
    allowed_tools: List[str]
    goal: Optional[str]        # NEW: define target objective
    tool_executed: bool        # cleaner than "tools_done"


# -------------------------
# Base ReAct agent
# -------------------------
react_agent = create_react_agent(llm, langchain_tools)


# -------------------------
# Node: Goal Extractor
# -------------------------
def goal_extractor_node(state: AgentState) -> AgentState:
    """
    Extracts or re-extracts the goal from the last human message.
    This helps keep hallucinations in check by giving the agent a persistent anchor.
    """
    msgs = state["messages"]
    user_input = msgs[-1].content

    prompt = [
        HumanMessage(
            content=(
                "Extract the user's goal in one short sentence. "
                "Return ONLY the goal, nothing else.\n\n"
                f"User: {user_input}"
            )
        )
    ]
    goal_msg = llm.invoke(prompt)
    goal = goal_msg.content.strip()

    return {
        **state,
        "goal": goal
    }


# -------------------------
# Node: Tool Call Interceptor (Improved)
# -------------------------
def tool_call_node(state: AgentState) -> AgentState:
    msgs = state["messages"]
    last = msgs[-1]

    # No tool call
    if not isinstance(last, AIMessage) or not hasattr(last, "tool_calls"):
        return state

    allowed = state["allowed_tools"]
    executed_messages = []

    for call in last.tool_calls:
        tool_name = call["name"]
        args = call["args"]

        if tool_name not in allowed:
            # Replace hallucinated tool call with a warning
            executed_messages.append(
                ToolMessage(
                    content=f"Cannot use '{tool_name}'. Not an allowed tool. Replanning required.",
                    name=tool_name,
                    tool_call_id=call["id"]
                )
            )
            continue

        # Safe execution
        try:
            if tool_name == "post_job_on_indeed":
                result = post_job_on_indeed(**args)
            elif tool_name == "shortlist_candidates":
                result = shortlist_candidates(**args)
            elif tool_name == "schedule_interview":
                result = schedule_interview(**args)
            else:
                result = "Unknown tool."

            executed_messages.append(
                ToolMessage(
                    content=str(result),
                    name=tool_name,
                    tool_call_id=call["id"]
                )
            )

        except Exception as e:
            executed_messages.append(
                ToolMessage(
                    content=f"Tool failed: {str(e)}",
                    name=tool_name,
                    tool_call_id=call["id"]
                )
            )

    return {
        **state,
        "messages": msgs + executed_messages,
        "tool_executed": True
    }


# -------------------------
# Node: Summarizer
# -------------------------
def final_summary_node(state: AgentState) -> AgentState:
    msgs = state["messages"]
    goal = state.get("goal", "the task")
    prompt = [
        *msgs,
        HumanMessage(content=f"Summarize what was done to achieve the goal: {goal}.")
    ]
    summary = llm.invoke(prompt)

    return {
        **state,
        "messages": msgs + [summary]
    }


# -------------------------
# Graph wiring
# -------------------------
graph = StateGraph(AgentState)

graph.add_node("extract_goal", goal_extractor_node)
graph.add_node("agent", react_agent)
graph.add_node("tool_handler", tool_call_node)
graph.add_node("summarizer", final_summary_node)

graph.set_entry_point("extract_goal")

# Flow: goal -> agent -> tools -> summarizer
graph.add_edge("extract_goal", "agent")
graph.add_edge("agent", "tool_handler")

def routing(state: AgentState):
    if state["tool_executed"]:
        return "summarizer"
    return "agent"

graph.add_conditional_edges(
    "tool_handler",
    routing,
    {
        "summarizer": "summarizer",
        "agent": "agent"
    }
)

graph.add_edge("summarizer", END)

hr_agent_graph = graph.compile()