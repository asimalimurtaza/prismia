from typing import TypedDict, List, Optional
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent


class AgentState(TypedDict):
    messages: List[BaseMessage]
    allowed_tools: List[str]
    goal: Optional[str]
    tool_executed: bool


class BaseAgentGraph:
    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools
        self.react_agent = None
        self.graph = StateGraph(AgentState)
        self._register_base_nodes()
        self._wire_base_flow()

    # GENERIC GOAL EXTRACTOR
    def goal_node(self, state: AgentState) -> AgentState:
        msgs = state["messages"]
        user_input = msgs[-1].content

        msg = self.llm.invoke([
            HumanMessage(
                content=f"Extract the user’s goal in one sentence, return only the goal.\nUser: {user_input}"
            )
        ])
        return {
            **state,
            "goal": msg.content.strip()
        }

    # GENERIC TOOL FILTER NODE for Base AgentGraph, Right now its not needed in here
    # def filter_tools_node(self, state: AgentState) -> AgentState:
    #     goal = (state.get("goal") or "").lower()

    #     tool_map = {
    #         "post_job_on_indeed": ["post", "job", "hire", "opening"],
    #         "shortlist_candidates": ["shortlist", "candidates"],
    #         "schedule_interview": ["interview", "schedule"],
    #         "draft_offer_letter": ["offer", "letter"],
    #         "send_assessment": ["assessment", "test"]
    #     }

    #     allowed = []

    #     for tool in self.tools:
    #         name = tool.name
    #         if any(k in goal for k in tool_map.get(name, [])):
    #             allowed.append(name)

    #     if not allowed:
    #         allowed = []  # hard fallback to no tools

    #     return {
    #         **state,
    #         "allowed_tools": allowed
    #     }

    # GENERIC TOOL CALL NODE
    def tool_call_node(self, state: AgentState) -> AgentState:
        msgs = state["messages"]
        last = msgs[-1]

        if not isinstance(last, AIMessage) or not hasattr(last, "tool_calls"):
            return state

        allowed = state["allowed_tools"]
        executed_messages = []

        for call in last.tool_calls:
            tool_name = call["name"]
            args = call["args"]

            if tool_name not in allowed:

                executed_messages.append(
                    ToolMessage(
                        content=f"Tool '{tool_name}' not allowed. Replan.",
                        name=tool_name,
                        tool_call_id=call["id"]
                    )
                )
                continue

            try:
                tool_fn = next(t for t in self.tools if t.name == tool_name)
                result = tool_fn.run(args)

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
            "tool_executed": True,
            "allowed_tools": [],  # reset allowed tools after tool execution
        }

    # GENERIC DYNAMIC AGENT NODE for filtering tools
    def _dynamic_agent_node(self, state: AgentState) -> AgentState:
        allowed = state.get("allowed_tools", [])

        filtered_tools = [
            t for t in self.tools if t.name in allowed
        ]

        if not in filtered_tools:
            return {
                **state,
                "messages": state["messages"] + [AIMessage(content="No tools are allowed to be used at this time.")]
            }

        agent = create_react_agent(self.llm, filtered_tools)
        return agent.invoke(state)

    # GENERIC FINAL SUMMARY NODE
    def summary_node(self, state: AgentState) -> AgentState:
        msgs = state["messages"]
        goal = state.get("goal", "the task")
        summary = self.llm.invoke([
            *msgs,
            HumanMessage(content=f"Summarize what was done to achieve: {goal}")
        ])
        return {
            **state,
            "messages": msgs + [summary]
        }

    # REGISTER NODES
    def _register_base_nodes(self):
        self.graph.add_node("extract_goal", self.goal_node)
        # no need for generic tool filter now
        # self.graph.add_node("filter_tools", self.filter_tools_node)
        self.graph.add_node("agent", self._dynamic_agent_node)
        self.graph.add_node("tool_handler", self.tool_call_node)
        self.graph.add_node("summarizer", self.summary_node)
        self.graph.set_entry_point("extract_goal")

    # BASE FLOW
    def routing(self, state: AgentState):
        if state["tool_executed"]:
            return "summarizer"
        return "agent"

    def _wire_base_flow(self):
        self.graph.add_edge("extract_goal", "agent")
        # no need for generic tool filter now
        # self.graph.add_edge("filter_tools", "agent")

        self.graph.add_edge("agent", "tool_handler")
        # self.graph.add_conditional_edges(
        #     "tool_handler",
        #     self.routing,
        #     {"agent": "agent", "summarizer": "summarizer"}
        # )

        # direct wiring without conditionals to stop infinite loops
        self.graph.add_edge("tool_handler", "summarizer")
        self.graph.add_edge("summarizer", END)

    # FINAL BUILD
    def compile(self):
        return self.graph.compile()
