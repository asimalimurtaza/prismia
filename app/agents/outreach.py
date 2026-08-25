from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.tools.providers.email_provider import get_email_provider


@tool
def send_candidate_email(recipient_email: str, subject: str, body: str) -> str:
    """
    Sends an email outreach message to a candidate.
    """
    if not recipient_email or not subject or not body:
        return "Recipient email, subject, and body are required."

    provider = get_email_provider()
    success = provider.send_email(recipient_email, subject, body)
    return f"Email dispatch result for {recipient_email}: {success}"


@tool
def draft_offer_letter(candidate_name: str, job_title: str, salary: str, start_date: str) -> str:
    """
    Drafts an official offer letter for a candidate.
    """
    letter = (
        f"DEAR {candidate_name.upper()},\n\n"
        f"We are thrilled to offer you the position of {job_title}.\n"
        f"Offered Compensation: {salary}\n"
        f"Anticipated Start Date: {start_date}\n\n"
        f"Please review and accept this offer."
    )
    return letter


class OutreachAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [send_candidate_email, draft_offer_letter]
        super().__init__(llm, tools, name="OutreachAgent")
