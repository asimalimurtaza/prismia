import yaml
from typing import TypedDict, Sequence, Annotated, Dict, Any
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages


class ResumeWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    job_role: str
    outputs: Dict[str, Any]


def interpolate_args(arg_spec: dict, state: ResumeWorkflowState):
    resolved = {}
    for key, value in arg_spec.items():
        if isinstance(value, str) and value.startswith("{{") and value.endswith("}}"):
            state_key = value.strip("{}")
            resolved[key] = state.get(state_key)
        else:
            resolved[key] = value
    return resolved


def build_resume_graph_from_yaml(yaml_path, agent_tools):
    with open(yaml_path) as f:
        wf_def = yaml.safe_load(f)

    steps = wf_def["steps"]
    graph = StateGraph(ResumeWorkflowState)

    tool_map = {t.name: t for t in agent_tools}
    print("Tools:", tool_map)

    for step in steps:
        step_id = step["id"]
        tool_name = step["tool_name"]
        args_spec = step.get("args", {})

        tool = tool_map[tool_name]

        # FIXED: ToolNode only accepts the tool POSITIONALLY
        tool_node = ToolNode([tool])

        def node_fn(state, tool=tool, args_spec=args_spec, step_id=step_id):
            resolved_args = interpolate_args(args_spec, state)
            print("args passed to workflow",resolved_args)
            output = tool.func(**resolved_args)
            state["outputs"][step_id] = output
            return state

        graph.add_node(step_id, node_fn)

    # chain nodes sequentially
    for i in range(len(steps) - 1):
        graph.add_edge(steps[i]["id"], steps[i + 1]["id"])

    graph.set_entry_point(steps[0]["id"])

    print("Loaded workflow:", [s["id"] for s in steps])

    return graph.compile()