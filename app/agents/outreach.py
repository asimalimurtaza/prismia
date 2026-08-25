import json
import uuid
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.tools.providers.email_provider import get_email_provider
from jinja2 import Template


EMAIL_TEMPLATES = {
    "interview_invite": """
    <h2>Hi {{ candidate_name }},</h2>
    <p>We are excited to invite you for an interview for the <strong>{{ job_title }}</strong> role at Prismia!</p>
    <p>Please click the link below to select your preferred time slot:</p>
    <p><a href="{{ booking_link }}">Book Your Interview Slot</a></p>
    <p>Best regards,<br>Prismia HR Team</p>
    """,
    "assessment_link": """
    <h2>Hi {{ candidate_name }},</h2>
    <p>As part of our recruitment process for <strong>{{ job_title }}</strong>, please complete the technical assessment:</p>
    <p><a href="{{ assessment_link }}">Start Assessment</a></p>
    <p>Best regards,<br>Prismia Recruitment Team</p>
    """,
    "offer_letter": """
    <h2>Congratulations {{ candidate_name }}!</h2>
    <p>We are delighted to offer you the position of <strong>{{ job_title }}</strong> at Prismia with an annual compensation of <strong>{{ salary }}</strong>.</p>
    <p>Please review and sign your offer letter online:</p>
    <p><a href="{{ esign_link }}">Sign Offer Letter</a></p>
    <p>Anticipated Start Date: {{ start_date }}</p>
    """
}


@tool
def send_candidate_email(recipient_email: str, subject: str, body: str) -> str:
    """
    Sends an email outreach message to a candidate via configured provider adapter.
    """
    if not recipient_email or not subject or not body:
        return "Recipient email, subject, and body are required."

    provider = get_email_provider()
    success = provider.send_email(recipient_email, subject, body)
    return f"Email dispatch result for {recipient_email}: {success}"


@tool
def render_and_send_template_email(template_name: str, candidate_email: str, context_json: str) -> str:
    """
    Renders a HTML email template ('interview_invite', 'assessment_link', 'offer_letter') and sends it.
    """
    if template_name not in EMAIL_TEMPLATES:
        return f"Unknown template: {template_name}. Available: {list(EMAIL_TEMPLATES.keys())}"

    try:
        ctx = json.loads(context_json) if isinstance(context_json, str) else context_json
        template = Template(EMAIL_TEMPLATES[template_name])
        html_body = template.render(**ctx)
        
        subject = f"Update regarding your application at Prismia ({template_name.replace('_', ' ').title()})"
        provider = get_email_provider()
        success = provider.send_email(candidate_email, subject, html_body)
        return f"Template email '{template_name}' sent to {candidate_email}. Success: {success}"
    except Exception as e:
        return f"Error rendering email template: {str(e)}"


@tool
def send_candidate_sms(phone_number: str, message: str) -> str:
    """
    Sends an SMS or WhatsApp notification to a candidate for interview reminders.
    """
    if not phone_number or not message:
        return "Phone number and message content are required."

    print(f"[SMS PROVIDER MOCK] Sending SMS to {phone_number}: {message}")
    return f"SMS notification successfully sent to {phone_number}."


@tool
def generate_esignature_offer_link(candidate_email: str, job_title: str, salary: str, start_date: str) -> str:
    """
    Generates a secure, trackable e-signature offer letter link for digital candidate acceptance.
    """
    sig_id = str(uuid.uuid4())[:8]
    esign_url = f"https://prismia.hr/esign/offer/{sig_id}"
    
    res = {
        "esign_link": esign_url,
        "candidate_email": candidate_email,
        "job_title": job_title,
        "salary": salary,
        "start_date": start_date,
        "signature_id": sig_id,
        "status": "pending_signature"
    }
    return json.dumps(res, indent=2)


@tool
def draft_offer_letter(candidate_name: str, job_title: str, salary: str, start_date: str) -> str:
    """
    Drafts an official text offer letter for a candidate.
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
        tools = [
            send_candidate_email,
            render_and_send_template_email,
            send_candidate_sms,
            generate_esignature_offer_link,
            draft_offer_letter
        ]
        super().__init__(llm, tools, name="OutreachAgent")
