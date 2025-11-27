from agents.base_agent import BaseAgentGraph
from tools.tools import (
    post_job_on_indeed,
    shortlist_candidates,
    schedule_interview,
    draft_offer_letter,
    send_assessment,
)

class HRAgentGraph(BaseAgentGraph):
    def __init__(self, llm):
        tools = [
            post_job_on_indeed,
            shortlist_candidates,
            schedule_interview,
            draft_offer_letter,
        ]
        super().__init__(llm, tools)

    # OPTIONAL: Override routing logic
    def routing(self, state):
        # HR might sometimes loop tools again before summarizing
        if state["tool_executed"]:
            return "summarizer"
        return "agent"
