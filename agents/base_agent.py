# from typing import TypedDict, List, Optional
# from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
# from langgraph.graph import StateGraph, END
# from langgraph.prebuilt import create_react_agent
#
#
# class AgentState(TypedDict):
#     messages: List[BaseMessage]
#     allowed_tools: List[str]
#     goal: Optional[str]
#     tool_executed: bool
#     intended_calls: List[dict]
#     agent_ran: bool  # new
#
#
# class BaseAgentGraph:
#     def __init__(self, llm, tools):
#         self.llm = llm
#         self.tools = tools
#         self.react_agent = None
#         self.graph = StateGraph(AgentState)
#         self._register_base_nodes()
#         self._wire_base_flow()
#
#     # GENERIC GOAL EXTRACTOR
#     def goal_node(self, state: AgentState) -> AgentState:
#         msgs = state["messages"]
#         user_input = msgs[-1].content
#
#         msg = self.llm.invoke([
#             HumanMessage(
#                 content=f"Extract the user’s goal in one sentence, return only the goal.\nUser: {user_input}"
#             )
#         ])
#         return {
#             **state,
#             "goal": msg.content.strip()
#         }
#
#     # GENERIC TOOL CALL NODE
#     def tool_call_node(self, state: AgentState) -> AgentState:
#         msgs = state["messages"]
#         last = msgs[-1]
#
#         if not isinstance(last, AIMessage) or not hasattr(last, "tool_calls"):
#             return state
#
#         allowed = state["allowed_tools"]
#         executed_messages = []
#         executed = state.get("executed_tools", [])
#
#         for call in last.tool_calls:
#             tool_name = call["name"]
#             args = call["args"]
#
#             if tool_name not in allowed:
#                 executed_messages.append(
#                     ToolMessage(
#                         content=f"Tool '{tool_name}' not allowed. Replan.",
#                         name=tool_name,
#                         tool_call_id=call["id"]
#                     )
#                 )
#                 continue
#
#             if tool_name in executed:
#                 # Skip tools already executed
#                 executed_messages.append(
#                     ToolMessage(
#                         content=f"Tool '{tool_name}' already executed.",
#                         name=tool_name,
#                         tool_call_id=call["id"]
#                     )
#                 )
#                 continue
#
#             try:
#                 tool_fn = next(t for t in self.tools if t.name == tool_name)
#                 result = tool_fn.run(args)
#
#                 executed_messages.append(
#                     ToolMessage(
#                         content=str(result),
#                         name=tool_name,
#                         tool_call_id=call["id"]
#                     )
#                 )
#                 executed.append(tool_name)  # mark as executed
#
#             except Exception as e:
#                 executed_messages.append(
#                     ToolMessage(
#                         content=f"Tool failed: {str(e)}",
#                         name=tool_name,
#                         tool_call_id=call["id"]
#                     )
#                 )
#
#         return {
#             **state,
#             "messages": msgs + executed_messages,
#             "executed_tools": executed,
#             "tool_executed": True
#         }
#
#     def rebuild_agent(self, allowed_tools: list):
#         """Recreate the ReAct agent with a filtered set of tools."""
#         filtered = [t for t in self.tools if t.name in allowed_tools]
#         self.react_agent = create_react_agent(self.llm, filtered)
#
#     def _dynamic_agent_node(self, state: AgentState) -> AgentState:
#         if state.get("agent_ran"):
#             return state  # already invoked, prevent recursion
#
#         if self.react_agent is None:
#             self.react_agent = create_react_agent(self.llm, self.tools)
#
#         new_state = dict(state)
#         new_state["agent_ran"] = True  # mark as invoked
#         return self.react_agent.invoke(new_state)
#
#     # GENERIC FINAL SUMMARY NODE
#     def summary_node(self, state: AgentState) -> AgentState:
#         msgs = state["messages"]
#         goal = state.get("goal", "the task")
#
#         # Generate summary only if there were tools executed
#         if state.get("tool_executed", False):
#             summary_msg = self.llm.invoke([
#                 *msgs,
#                 HumanMessage(content=f"Summarize in 2-3 lines what was done to achieve: {goal}")
#             ])
#             msgs.append(summary_msg)
#
#         # Keep all previous messages, including tool results
#         return {
#             **state,
#             "messages": msgs
#         }
#     # REGISTER NODES
#     def _register_base_nodes(self):
#         self.graph.add_node("extract_goal", self.goal_node)
#         self.graph.add_node("agent", self._dynamic_agent_node)
#         self.graph.add_node("tool_handler", self.tool_call_node)
#         self.graph.add_node("summarizer", self.summary_node)
#         self.graph.set_entry_point("extract_goal")
#
#     # BASE FLOW
#     def routing(self, state: AgentState):
#         if state["tool_executed"]:
#             return "summarizer"
#         return "agent"
#
#     def _wire_base_flow(self):
#         self.graph.add_edge("extract_goal", "agent")
#         self.graph.add_edge("agent", "tool_handler")
#         self.graph.add_edge("tool_handler", "summarizer")
#         self.graph.add_edge("summarizer", END)
#
#     # FINAL BUILD
#     def compile(self):
#         return self.graph.compile()