from typing import TypedDict, List, Optional, Any
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel


class AgentState(TypedDict):
    session_id: str
    messages: List[BaseMessage]
    allowed_tools: List[str]
    goal: Optional[str]
    tool_executed: bool
    executed_tools: List[str]
    intended_calls: List[dict]
    agent_ran: bool
    summary: Optional[str]


class BaseAgentGraph:
    """
    Standard base state graph agent for enterprise orchestration sub-agents.
    """
    def __init__(self, llm: BaseChatModel, tools: List[Any], name: str = "BaseAgent"):
        self.name = name
        self.llm = llm
        self.tools = tools
        self.tool_map = {t.name: t for t in tools}
        self.graph = StateGraph(AgentState)
        self._register_base_nodes()
        self._wire_base_flow()

    def goal_node(self, state: AgentState) -> AgentState:
        msgs = state.get("messages", [])
        if not msgs:
            return state

        user_input = msgs[-1].content
        try:
            msg = self.llm.invoke([
                HumanMessage(
                    content=f"Extract the primary goal/intent from this user input in one concise sentence.\nInput: {user_input}"
                )
            ])
            goal = msg.content.strip()
        except Exception:
            goal = str(user_input)

        return {
            **state,
            "goal": goal,
            "executed_tools": state.get("executed_tools", []),
            "tool_executed": False
        }

    def agent_node(self, state: AgentState) -> AgentState:
        msgs = state.get("messages", [])
        bound_llm = self.llm.bind_tools(self.tools) if self.tools else self.llm
        
        try:
            response = bound_llm.invoke(msgs)
            return {
                **state,
                "messages": msgs + [response],
                "agent_ran": True
            }
        except Exception as e:
            err_msg = AIMessage(content=f"Agent process error: {str(e)}")
            return {
                **state,
                "messages": msgs + [err_msg],
                "agent_ran": True
            }

    def tool_call_node(self, state: AgentState) -> AgentState:
        msgs = state.get("messages", [])
        if not msgs:
            return state

        last_msg = msgs[-1]
        if not isinstance(last_msg, AIMessage) or not hasattr(last_msg, "tool_calls") or not last_msg.tool_calls:
            return state

        executed_messages = []
        executed = list(state.get("executed_tools", []))

        for call in last_msg.tool_calls:
            tool_name = call.get("name")
            args = call.get("args", {})
            call_id = call.get("id", "tool_call")

            if tool_name not in self.tool_map:
                executed_messages.append(
                    ToolMessage(
                        content=f"Tool '{tool_name}' is not recognized.",
                        name=tool_name,
                        tool_call_id=call_id
                    )
                )
                continue

            try:
                tool_fn = self.tool_map[tool_name]
                result = tool_fn.invoke(args) if hasattr(tool_fn, "invoke") else tool_fn.run(args)
                executed_messages.append(
                    ToolMessage(
                        content=str(result),
                        name=tool_name,
                        tool_call_id=call_id
                    )
                )
                executed.append(tool_name)
            except Exception as e:
                executed_messages.append(
                    ToolMessage(
                        content=f"Tool execution failed: {str(e)}",
                        name=tool_name,
                        tool_call_id=call_id
                    )
                )

        return {
            **state,
            "messages": msgs + executed_messages,
            "executed_tools": executed,
            "tool_executed": True
        }

    def summary_node(self, state: AgentState) -> AgentState:
        msgs = state.get("messages", [])
        goal = state.get("goal", "the requested task")

        if state.get("tool_executed", False):
            try:
                summary_msg = self.llm.invoke(
                    msgs + [HumanMessage(content=f"Provide a brief 2-sentence summary of the action taken for: {goal}")]
                )
                return {
                    **state,
                    "messages": msgs + [summary_msg],
                    "summary": summary_msg.content
                }
            except Exception:
                pass

        return state

    def should_continue(self, state: AgentState) -> str:
        msgs = state.get("messages", [])
        if not msgs:
            return "end"

        last = msgs[-1]
        if isinstance(last, AIMessage) and hasattr(last, "tool_calls") and last.tool_calls:
            return "tool_handler"
        return "summarizer"

    def _register_base_nodes(self):
        self.graph.add_node("extract_goal", self.goal_node)
        self.graph.add_node("agent", self.agent_node)
        self.graph.add_node("tool_handler", self.tool_call_node)
        self.graph.add_node("summarizer", self.summary_node)
        self.graph.set_entry_point("extract_goal")

    def _wire_base_flow(self):
        self.graph.add_edge("extract_goal", "agent")
        self.graph.add_conditional_edges("agent", self.should_continue, {
            "tool_handler": "tool_handler",
            "summarizer": "summarizer"
        })
        self.graph.add_edge("tool_handler", "agent")
        self.graph.add_edge("summarizer", END)

    def compile(self, checkpointer=None):
        return self.graph.compile(checkpointer=checkpointer)
