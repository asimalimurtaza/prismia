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
            schedule_interview,
            send_assessment,
            draft_offer_letter,
            post_job_on_indeed,
            shortlist_candidates,
        ]
        super().__init__(llm, tools)

    # overriding goal_node to also filter tools based on user input, not optimal but simple way
    def goal_node(self, state):
        msgs = state["messages"]
        user_input = msgs[-1].content.lower()

        allowed = []

        if "interview" in user_input:
            allowed.append("schedule_interview")

        if "assessment" in user_input:
            allowed.append("send_assessment")

        if "offer" in user_input:
            allowed.append("draft_offer_letter")

        if "job" in user_input:
            allowed.append("post_job_on_indeed")
            
        if "shortlist" in user_input:
            allowed.append("shortlist_candidates")

        goal = f"The user's goal is to {user_input}"

        return {
            **state,
            "goal": goal,
            "allowed_tools": allowed,
        }

    def routing(self, state):
        # Only allow summarizer if a tool was executed
        if state.get("tool_executed"):
            return "summarizer"
        return "agent"
