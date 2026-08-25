from typing import TypedDict, List, Optional
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel


class RoutingDecision(BaseModel):
    next_agent: str = Field(
        ...,
        description="The name of the target agent to route to: 'resume_screening', 'interview_scheduling', 'outreach', 'evaluation', or 'FINISH'"
    )
    instruction: str = Field(..., description="Specific instructions for the selected agent")


class SupervisorState(TypedDict):
    session_id: str
    messages: List[BaseMessage]
    current_agent: Optional[str]
    agent_history: List[str]
    final_response: Optional[str]


class RecruitmentSupervisor:
    """
    Supervisor / Orchestrator Agent that inspects incoming user goals and routes to
    specialized sub-agents.
    """
    def __init__(self, llm: BaseChatModel):
        self.llm = llm
        self.graph = StateGraph(SupervisorState)
        self._register_nodes()
        self._wire_flow()

    def route_intent(self, state: SupervisorState) -> SupervisorState:
        msgs = state.get("messages", [])
        if not msgs:
            return {**state, "current_agent": "FINISH"}

        last_user_msg = msgs[-1].content
        system_prompt = (
            "You are the Master Orchestrator of an AI Recruitment System.\n"
            "Analyze the user's request and determine which specialized sub-agent should handle it:\n"
            "- 'resume_screening': Bulk resume parsing, skill matching, candidate ranking against JDs.\n"
            "- 'interview_scheduling': Scheduling interviews, slot checking, booking calls.\n"
            "- 'outreach': Candidate communication, emailing, assessment invites, offer letters.\n"
            "- 'evaluation': Candidate feedback summaries, interview scorecards, hiring recommendations.\n"
            "- 'FINISH': If the request can be directly answered without specialized sub-agents."
        )

        try:
            decision = self.llm.with_structured_output(RoutingDecision).invoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"User Request: {last_user_msg}"}
            ])
            next_target = decision.next_agent
        except Exception:
            next_target = "FINISH"

        history = list(state.get("agent_history", []))
        history.append(next_target)

        return {
            **state,
            "current_agent": next_target,
            "agent_history": history
        }

    def _register_nodes(self):
        self.graph.add_node("orchestrator", self.route_intent)
        self.graph.set_entry_point("orchestrator")

    def _wire_flow(self):
        self.graph.add_conditional_edges("orchestrator", lambda s: s.get("current_agent", "FINISH"), {
            "resume_screening": END,
            "interview_scheduling": END,
            "outreach": END,
            "evaluation": END,
            "FINISH": END
        })

    def compile(self, checkpointer=None):
        return self.graph.compile(checkpointer=checkpointer)
