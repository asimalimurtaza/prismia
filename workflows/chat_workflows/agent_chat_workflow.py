import os
from typing import TypedDict, Sequence, Annotated
import dotenv
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from tools.hr_chat.agent_chat_tools import (add_candidate_agent, get_candidate_resume, search_candidates_by_source, search_candidates_by_skill,
                                            get_candidate_screening_history, get_top_candidates_for_job, get_job_details, list_active_jobs,
                                            delete_candidate, fetch_candidate_details, candidate_exists, get_upcoming_interviews, update_interview_status,
                                            get_recent_candidates, get_candidates_by_source, get_candidate_by_email,
                                            get_resume_parsed_data, get_resume_text, list_uploaded_resumes,
                                            get_resume_by_file_name, search_jobs_by_skill, get_job_by_jd_id,
                                            get_jobs_by_experience, get_screening_details, get_shortlisted_candidates,
                                            get_rejected_candidates, get_screening_feedback,
                                            get_best_matching_candidate, get_interview_details,
                                            get_candidate_interviews, get_interviews_by_status,
                                            get_pending_email_interviews, get_interviewer_schedule,
                                            list_candidates, count_candidates, update_candidate,
                                            get_top_skills_from_resumes,get_todays_interviews,get_overdue_interviews,get_interviews_needing_email,
                                            get_most_applied_jobs,get_best_candidate_for_interview,get_failed_screenings

                                            )
from stores.memory_store import MEMORY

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
tools = [add_candidate_agent, get_candidate_resume, search_candidates_by_source, search_candidates_by_skill,
                                            get_candidate_screening_history, get_top_candidates_for_job, get_job_details, list_active_jobs,
                                            delete_candidate, fetch_candidate_details, candidate_exists, get_upcoming_interviews, update_interview_status,
                                            list_candidates, count_candidates, update_candidate,get_recent_candidates, get_candidates_by_source, get_candidate_by_email,
                                            get_resume_parsed_data, get_resume_text, list_uploaded_resumes,
                                            get_resume_by_file_name, search_jobs_by_skill, get_job_by_jd_id,
                                            get_jobs_by_experience, get_screening_details, get_shortlisted_candidates,
                                            get_rejected_candidates, get_screening_feedback,
                                            get_best_matching_candidate, get_interview_details,
                                            get_candidate_interviews, get_interviews_by_status,
                                            get_pending_email_interviews, get_interviewer_schedule,
                                            get_top_skills_from_resumes,get_todays_interviews,get_overdue_interviews,get_interviews_needing_email,
                                            get_most_applied_jobs,get_best_candidate_for_interview,get_failed_screenings
         ]

# LLM MODEL
modelGROQ = ChatGroq(
    model=MODEL,
    temperature=0.1,
    max_tokens=1500,
    timeout=None,
    max_retries=1,
).bind_tools(tools)

# AGENT STATE
class AgentState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]

# AGENT LOGIC
def agent_node(state: AgentState) -> AgentState:
    """Main LLM step. Tool calls appear automatically."""
    session_id = state["session_id"]

    # Load local memory
    history = MEMORY[session_id]

    # If memory gets too long, compress it
    if len(history) > MAX_MEMORY_MESSAGES:
        summary = summarize_history(history)
        MEMORY[session_id] = [{"role": "system", "content": f"Summary: {summary}"}]

    # Build the system prompt with memory
    system_prompt = SystemMessage(
        content=f"""
You are an HR agent. Based on the user's request, decide if you need to call a tool.
Use a tool only if necessary. Once done, respond concisely."""
    )

    # Incoming user message is already inside state["messages"]
    messages = [system_prompt] + state["messages"]
    response = modelGROQ.invoke(messages)

    # Log assistant response
    MEMORY[session_id].append({
        "role": "user",
        "content": state["messages"][-1].content,
    })
    MEMORY[session_id].append({
        "role": "assistant",
        "content": response.content
    })
    # insert_message(str(uuid4()), session_id, "assistant", response.content)

    return {
        "session_id": session_id,
        "messages": state["messages"] + [response]
    }


# TOOL NODE: AUTOMATIC EXECUTION
# def tool_execution_node(state: AgentState) -> AgentState:
#     """Executes tool calls created by LLM automatically."""
#     session_id = state["session_id"]
#
#     last_msg = state["messages"][-1]
#
#     # No tool calls? Just continue
#     if not isinstance(last_msg, AIMessage) or not last_msg.tool_calls:
#         return state
#
#     tool_call = last_msg.tool_calls[0]  # LangGraph handles batching too
#
#     tool_name = tool_call["name"]
#     tool_args = tool_call["args"]
#
#     # Execute function
#     tool_fn = next(t for t in tools if t.name == tool_name)
#     result = tool_fn.run(tool_args)
#
#     # Log tool action
#     # insert_action(str(uuid4()), session_id, tool_name, str(tool_args), str(result))
#
#     # Produce ToolMessage for the agent
#     tool_msg = ToolMessage(
#         content=str(result),
#         name=tool_name,
#         tool_call_id=tool_call["id"]
#     )
#
#     print(tool_msg)
#
#     # insert_message(str(uuid4()), session_id, "tool", str(result))
#
#     return {
#         "session_id": session_id,
#         "messages": state["messages"] + [tool_msg]
#     }


# SHOULD CONTINUE?
def should_continue(state: AgentState):
    """Stop if last response didn't call a tool."""
    last = state["messages"][-1]

    if isinstance(last, AIMessage) and last.tool_calls:
        return "use_tool"

    return "end"


# FINAL MEMORY PERSIST
def persist_memory(state: AgentState):
    session_id = state["session_id"]
    last_user_msg = None

    # Save all messages in DB (dedupe handled outside)
    for msg in state["messages"]:
        role = "assistant"
        if isinstance(msg, HumanMessage):
            role = "user"
            last_user_msg = msg.content
        elif isinstance(msg, ToolMessage):
            role = "tool"
        # insert_message(str(uuid4()), session_id, role, msg.content)

    # insert_session(session_id, last_user_msg or "updated")

    return state


def summarize_history(history: list) -> str:
    text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
    prompt = [
        {"role": "system", "content": "Summarize the conversation so far. Max 200 tokens."},
        {"role": "user", "content": text}
    ]
    summary = modelGROQ.invoke(prompt).content
    return summary


# BUILD THE GRAPH
graph = StateGraph(AgentState)

graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(tools))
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

agent_app = graph.compile()
