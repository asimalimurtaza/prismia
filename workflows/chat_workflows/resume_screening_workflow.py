import os
from typing import TypedDict, Sequence, Annotated
import dotenv
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from tools.hr_chat.resume_screening_tools import (
    fetch_resumes_from_source,
    parse_embed_resumes,
    rank_score_resumes
)

# CONSTANTS
MAX_MEMORY_MESSAGES = 12

dotenv.load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not set.")
MODEL = os.getenv("MODEL")
if not MODEL:
    raise ValueError("MODEL is not set.")

# TOOLS
tools = [rank_score_resumes, parse_embed_resumes, fetch_resumes_from_source]

# LLM MODEL
modelGROQ = ChatGroq(
    model=MODEL,
    temperature=0.1,
    max_tokens=None,
    timeout=None,
    max_retries=1,
).bind_tools(tools)

# AGENT STATE
class ResumeWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    job_role: str

# LOCAL MEMORY
MEMORY = {}  # {session_id: [{"role": "user/assistant/system", "content": "..."}]}

# AGENT NODE
def resume_agent_node(state: ResumeWorkflowState) -> ResumeWorkflowState:
    """Main LLM step: decide which resume screening tool to call next."""
    session_id = state["session_id"]

    # initialize memory for session if not exists
    if session_id not in MEMORY:
        MEMORY[session_id] = []

    history = MEMORY[session_id]

    # Sliding window memory
    if len(history) > MAX_MEMORY_MESSAGES:
        summary = summarize_history(history)
        MEMORY[session_id] = [{"role": "system", "content": f"Summary: {summary}"}]
    print("Current message for llm to process:", state["messages"][-1].content)
    # system prompt
    system_prompt = SystemMessage(
        content="""
You are a Resume Screening Agent.
You help the user fetch resumes, parse/embed resumes, and rank/score resumes.
full sequence for screening workflow is: fetch_resumes_from_source -> parse_embed_resumes -> rank_score_resumes, 
but user can also ask to call any single step directly.
Dont call tools in parallel, call one tool at a time.
Respond concisely and only call tools when needed. 
"""
    )

    messages = [system_prompt] + MEMORY[session_id] + state["messages"]
    response = modelGROQ.invoke(messages)

    # append current user message + assistant response to memory
    MEMORY[session_id].append({"role": "user", "content": state["messages"][-1].content})
    MEMORY[session_id].append({"role": "assistant", "content": response.content})

    return {
        "session_id": session_id,
        "messages": state["messages"] + [response],
        "job_role": state["job_role"],
    }

# TOOL NODE (automatic execution)
tool_node = ToolNode(tools)

# SHOULD CONTINUE?
def should_continue(state: ResumeWorkflowState):
    """Continue if last AIMessage has tool calls."""
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "use_tool"
    return "end"

# MEMORY PERSIST (stub)
def persist_memory(state: ResumeWorkflowState):
    session_id = state["session_id"]
    # save messages to DB if needed
    return state

# HISTORY SUMMARY
def summarize_history(history: list) -> str:
    text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
    prompt_messages = [
        SystemMessage(content="Summarize the conversation so far. Max 200 tokens."),
        HumanMessage(content=text),
    ]
    summary = modelGROQ.invoke(prompt_messages).content
    return summary

# BUILD GRAPH
graph = StateGraph(ResumeWorkflowState)
graph.add_node("agent", resume_agent_node)
graph.add_node("tools", tool_node)
graph.add_node("persist", persist_memory)

graph.set_entry_point("agent")

graph.add_conditional_edges(
    "agent",
    should_continue,
    {
        "use_tool": "tools",
        "end": "persist",
    }
)

graph.add_edge("tools", "agent")

resume_workflow_app = graph.compile()
