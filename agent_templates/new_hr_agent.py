from typing import TypedDict, List, Optional, Dict
from pydantic import BaseModel
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langchain.agents import create_agent
from uuid import uuid4
from databases.postgres import get_db

from contexts.hr_chat_db_context import load_chat_context
from tools.mock_tools import (
    post_job_on_indeed,
    shortlist_candidates,
    schedule_interview,
    draft_offer_letter,
    send_assessment,
    post_job_on_linkedin,
    screen_resumes,
    conduct_background_check,
    send_rejection_email,
    onboard_new_hire,
    generate_interview_questions
)
from tools.hr_chat.db_crud_tools import (
    fetch_candidate_details,
    add_candidate_agent,
    update_candidate,
    delete_candidate,
    candidate_exists,
    count_candidates,
    search_candidates_by_status,
    list_candidates,
)
from tools.hr_chat.hr_general_util_functions import insert_session, insert_message, insert_action


# Structured output for tool + args
class ToolCall(BaseModel):
    tool_name: str
    args: Dict[str, str]

class UserIntent(BaseModel):
    summary_goal: str
    tools_to_call: List[ToolCall]


class AgentState(TypedDict):
    session_id: str
    messages: List[BaseMessage]
    allowed_tools: List[str]
    goal: Optional[str]
    tool_executed: bool
    intended_calls: List[dict]
    agent_ran: bool
    tool_results: List[str] | None
    plan: list | None

# ----- SINGLE HR AGENT -----
class HRAgent:
    def __init__(self, llm):
        self.llm = llm
        self.tools = [
            schedule_interview,
            send_assessment,
            draft_offer_letter,
            post_job_on_indeed,
            shortlist_candidates,
            post_job_on_linkedin,
            screen_resumes,
            conduct_background_check,
            send_rejection_email,
            onboard_new_hire,
            generate_interview_questions,
            fetch_candidate_details,
            add_candidate_agent,
            update_candidate,
            delete_candidate,
            candidate_exists,
            count_candidates,
            search_candidates_by_status,
            list_candidates,
        ]
        self.react_agent = None
        self.graph = StateGraph(AgentState)
        self._register_nodes()
        self._wire_flow()

    # ----- LOAD CONTEXT -----
    def load_context(self, state: AgentState) -> AgentState:
        session_id = state["session_id"]
        past_messages = load_chat_context(session_id)
        return {
            **state,
            "messages": past_messages + state["messages"]
        }

    # goal_node
    def goal_node(self, state: AgentState) -> AgentState:
        user_input = state["messages"][-1].content
        # Load your HR chat context if needed
        context_msgs = state["messages"]

        # Ask LLM to extract intent and map to tools
        intent = self.llm.with_structured_output(UserIntent).invoke([
            {
                "role": "system",
                "content": "You are an intelligent HR assistant. Determine exactly what the user wants and "
                           "select which tools to use with proper arguments."
            },
            {
                "role": "user",
                "content": f"""
    User input: "{user_input}"

    Available tools and args:
    - schedule_interview(candidate_name)
    - send_assessment(candidate_name, assessment_type)
    - draft_offer_letter(candidate_name, job_title)
    - post_job_on_indeed(job_title, location)
    - shortlist_candidates(job_title)
    - post_job_on_linkedin(job_title, location)
    - screen_resumes(job_title)
    - conduct_background_check(candidate_name)
    - send_rejection_email(candidate_name)
    - onboard_new_hire(candidate_name, start_date)
    - generate_interview_questions(job_title)
    - fetch_candidate_details(candidate_id)
    - add_candidate_agent(first_name, last_name, email, phone, status)
    - update_candidate(email, first_name, last_name, phone, status)
    - delete_candidate(candidate_email)
    - candidate_exists(email)
    - count_candidates()
    - search_candidates_by_status(status)
    - list_candidates()

    Return ONLY the tools the user wants and fill all args correctly.
    Also give a short summary of what the user wants to achieve.
    """
            }
        ])

        # Build allowed tools list
        allowed = [t.tool_name for t in intent.tools_to_call]
        # Rebuild agent with only selected tools
        self.rebuild_agent(allowed)

        return {
            **state,
            "goal": intent.summary_goal,
            "allowed_tools": allowed,
            "intended_calls": [t.dict() for t in intent.tools_to_call],
        }

    # ----- TOOL EXECUTION -----
    def tool_call_node(self, state: AgentState) -> AgentState:
        """
        Executes all intended tool calls sequentially.
        If a tool call is missing required args, asks user to provide them.
        """
        executed = state.get("tool_results", []) or []
        executed_tools = state.get("executed_tools", [])
        messages: List = state["messages"]

        for call in state["intended_calls"]:
            tool_name = call["tool_name"]
            args = call["args"]

            # Skip already executed
            if tool_name in executed_tools:
                continue

            # Check if tool is allowed
            if tool_name not in state["allowed_tools"]:
                messages.append(
                    ToolMessage(
                        content=f"Tool '{tool_name}' not allowed.",
                        name=tool_name,
                        tool_call_id=tool_name
                    )
                )
                continue

            # Check for missing args
            missing_args = [k for k, v in args.items() if v is None]
            if missing_args:
                # Ask user for missing info
                messages.append(
                    ToolMessage(
                        content=f"Missing arguments for {tool_name}: {missing_args}. Please provide them.",
                        name=tool_name,
                        tool_call_id=tool_name
                    )
                )
                continue

            try:
                # Run the tool
                tool_fn = next(t for t in self.tools if t.name == tool_name)
                result = tool_fn.run(args)
                messages.append(
                    ToolMessage(
                        content=str(result),
                        name=tool_name,
                        tool_call_id=tool_name
                    )
                )
                executed_tools.append(tool_name)
                executed.append(result)
            except Exception as e:
                messages.append(
                    ToolMessage(
                        content=f"Tool '{tool_name}' failed: {str(e)}",
                        name=tool_name,
                        tool_call_id=tool_name
                    )
                )
            print(messages)
        return {
            **state,
            "messages": messages,
            "tool_results": executed,
            "executed_tools": executed_tools,
            "tool_executed": len(executed) > 0
        }

    # ----- REACT AGENT CALL -----
    def rebuild_agent(self, allowed_tools: list):
        filtered = [t for t in self.tools if t.name in allowed_tools]
        self.react_agent = create_agent(self.llm, filtered)

    def agent_node(self, state: AgentState) -> AgentState:
        if state.get("agent_ran"):
            return state

        if self.react_agent is None:
            self.react_agent = create_agent(self.llm, self.tools)

        new_state = dict(state)
        new_state["agent_ran"] = True
        return self.react_agent.invoke(new_state)

    # ----- SUMMARY -----
    def summary_node(self, state: AgentState) -> AgentState:
        """
        Summarizes what was done by the agent in natural language
        and appends it to the conversation messages.
        """
        messages = state["messages"]
        goal = state.get("goal", "your request")
        tool_results = state.get("tool_results", [])

        if not tool_results:
            # Nothing executed, just inform the user
            messages.append(
                HumanMessage(content=f"No actions were performed for: {goal}")
            )
            return {**state, "messages": messages}

        # Ask LLM to summarize the results
        summary_prompt = f"""
        The user requested: {goal}.
        The following actions were performed:
        {tool_results}

        Summarize in 2-3 sentences what was done, in a clear, user-friendly way.
        """

        summary_msg = self.llm.invoke([HumanMessage(content=summary_prompt)])
        messages.append(summary_msg)

        # Reset tool tracking for next user input
        return {
            **state,
            "messages": messages,
            "tool_results": [],
            "executed_tools": [],
            "tool_executed": False
        }


    def persist_memory_node(self, state: AgentState) -> AgentState:
        session_id = state["session_id"]
        goal = state.get("goal")
    
        # 1. persist session        
        insert_session(session_id, goal)

        # 2. Persist messages
        for msg in state["messages"]:
            role = "assistant"
            if isinstance(msg, HumanMessage):
                role = "user"
            elif isinstance(msg, ToolMessage):
                role = "tool"
                
            content = msg.content
            insert_message(str(uuid4()), session_id, role, content)
            
        # 3. Persist tool actions
        for call, result in zip(
                state.get("intended_calls", []),
                state.get("tool_results", [])
        ):
            insert_action(str(uuid4()), session_id, call["tool_name"], call["args"], str(result))

        return state

    # ----- GRAPH nodes Registration & flow-----
    def _register_nodes(self):
        self.graph.add_node("load_context", self.load_context)
        self.graph.add_node("extract_goal", self.goal_node)
        self.graph.add_node("agent", self.agent_node)
        self.graph.add_node("tool_handler", self.tool_call_node)
        self.graph.add_node("summarizer", self.summary_node)
        self.graph.add_node("persist_memory", self.persist_memory_node)
        self.graph.set_entry_point("load_context")

    def _wire_flow(self):
        self.graph.add_edge("load_context", "extract_goal")
        self.graph.add_edge("extract_goal", "agent")
        self.graph.add_edge("agent", "tool_handler")
        self.graph.add_edge("tool_handler", "summarizer")
        self.graph.add_edge("summarizer", "persist_memory")
        self.graph.add_edge("persist_memory", END)

    # ----- COMPILE -----
    def compile(self):
        return self.graph.compile()
