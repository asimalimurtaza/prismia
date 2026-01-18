# import yaml
# from langgraph.graph import StateGraph
# from typing import List, Optional, TypedDict
# from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
# from langchain_core.tools import Tool
# class AgentState(TypedDict):
#     messages: List[BaseMessage]
#     allowed_tools: List[str]
#     goal: Optional[str]
#     tool_executed: bool
#     intended_calls: List[dict]

# def build_graph_from_yaml(yaml_path, agent_tools):
#     with open(yaml_path) as f:
#         wf_def = yaml.safe_load(f)

#     graph = StateGraph(AgentState)
#     step_outputs = {}

#     for step in wf_def["steps"]:
#         def step_fn(state, step=step):
#             tool_name = step["tool_name"]
#             args = {k: state.get(step_output.strip("{{}}"), v) for k,v in step.get("args", {}).items()}
#             tool_fn = next(t for t in agent_tools if t.name == tool_name)
#             result = tool_fn.run(args)
#             step_outputs[step["id"]] = result
#             return state
#         graph.add_node(step["id"], step_fn)

#     # wire nodes sequentially
#     for i in range(len(wf_def["steps"]) - 1):
#         graph.add_edge(wf_def["steps"][i]["id"], wf_def["steps"][i + 1]["id"])

#     print(f"Graph built from {yaml_path} with steps: {[step['id'] for step in wf_def['steps']]}")
#     print(graph.nodes)
#     return graph
    