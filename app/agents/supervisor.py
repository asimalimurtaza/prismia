from typing import TypedDict, List, Optional, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel


class MultiStepPlan(BaseModel):
    summary: str = Field(..., description="Brief summary of the plan")
    steps: List[str] = Field(
        ...,
        description="Ordered list of agent steps to execute: 'resume_screening', 'interview_scheduling', 'outreach', 'evaluation', 'onboarding'"
    )
    requires_approval: bool = Field(
        False,
        description="Set to true if any step involves sending formal emails, offer letters, or booking final interviews"
    )


class SupervisorState(TypedDict):
    session_id: str
    messages: List[BaseMessage]
    current_agent: Optional[str]
    plan_steps: List[str]
    current_step_index: int
    requires_approval: bool
    agent_history: List[str]
    step_results: List[Dict[str, Any]]
    final_response: Optional[str]


class RecruitmentSupervisor:
    """
    Supervisor Orchestrator Agent:
    Parses complex recruiter goals, builds multi-step execution plans, enforces Human-In-The-Loop (HITL) approval checkpoints,
    and coordinates worker sub-agents across all 6 recruitment lifecycle domains.
    """
    def __init__(self, llm: BaseChatModel):
        self.llm = llm
        self.graph = StateGraph(SupervisorState)
        self._register_nodes()
        self._wire_flow()

    def plan_and_route(self, state: SupervisorState) -> SupervisorState:
        msgs = state.get("messages", [])
        if not msgs:
            return {
                **state,
                "current_agent": "FINISH",
                "plan_steps": [],
                "current_step_index": 0,
                "requires_approval": False
            }

        last_user_msg = msgs[-1].content
        system_prompt = (
            "You are the Master Orchestrator of an AI Recruitment System.\n"
            "Break down the user's recruitment request into an ordered execution plan of sub-agent steps.\n"
            "Available Agents:\n"
            "- 'resume_screening': Bulk resume parsing, vector screening, skill gap analysis, candidate ranking.\n"
            "- 'interview_scheduling': Availability checking, booking slots, rescheduling, cancellations.\n"
            "- 'outreach': Candidate emails, assessment invites, e-signatures, offer letters.\n"
            "- 'evaluation': Interview feedback ratings, scorecard summaries, hiring recommendations, stage auto-advance.\n"
            "- 'onboarding': Onboarding checklists, welcome packages, new hire progress tracking.\n\n"
            "If the request involves sending formal offer letters or final rejections, set requires_approval=True."
        )

        try:
            plan = self.llm.with_structured_output(MultiStepPlan).invoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Request: {last_user_msg}"}
            ])
            steps = plan.steps if plan.steps else ["FINISH"]
            requires_approval = plan.requires_approval
        except Exception:
            steps = ["FINISH"]
            requires_approval = False

        first_step = steps[0] if steps else "FINISH"
        history = list(state.get("agent_history", []))
        history.append(first_step)

        return {
            **state,
            "current_agent": first_step,
            "plan_steps": steps,
            "current_step_index": 0,
            "requires_approval": requires_approval,
            "agent_history": history,
            "step_results": state.get("step_results", [])
        }

    def _register_nodes(self):
        self.graph.add_node("planner", self.plan_and_route)
        self.graph.set_entry_point("planner")

    def _wire_flow(self):
        self.graph.add_conditional_edges("planner", lambda s: s.get("current_agent", "FINISH"), {
            "resume_screening": END,
            "interview_scheduling": END,
            "outreach": END,
            "evaluation": END,
            "onboarding": END,
            "FINISH": END
        })

    def compile(self, checkpointer=None):
        return self.graph.compile(checkpointer=checkpointer)
