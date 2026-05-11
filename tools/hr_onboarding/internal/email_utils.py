import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

DEV_MODE = os.getenv("DEV_MODE", "true").lower() == "true"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")


def _send_email(to: str, subject: str, body: str) -> str:
    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return "Email failed: SMTP_EMAIL or SMTP_PASSWORD not set in .env"
    try:
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = SMTP_EMAIL
        msg["To"] = to
        msg.attach(MIMEText(body, "plain"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.sendmail(SMTP_EMAIL, [to], msg.as_string())
        return f"Email sent to {to}"
    except smtplib.SMTPAuthenticationError:
        return "Email failed: wrong SMTP credentials"
    except smtplib.SMTPException as e:
        return f"Email failed: {e}"


def send_document_request_email(employee: dict, candidate_id: str) -> str:
    name = employee["full_name"]
    to = employee["email"]
    job_role = employee["job_role"]
    form_link = f"http://localhost:3000/onboarding/submit-documents/{candidate_id}"

    subject = f"Action required: Submit your documents — {job_role} at Prismia"
    body = f"""
Hi {name},

Congratulations on your offer for the {job_role} role at Prismia!

To complete your onboarding please submit your documents here:
{form_link}

You will need to provide:
  1. NDA signature confirmation
  2. Government-issued ID proof
  3. Bank account details for payroll
  4. Emergency contact information

Once received, we will send your welcome email with all account details.

Prismia HR Team
"""
    if DEV_MODE:
        print(f"[DEV - DOCUMENT REQUEST] To: {to}")
        print(f"[DEV - DOCUMENT REQUEST] Link: {form_link}")
        print(f"[DEV - DOCUMENT REQUEST] Body: {body}")
        return f"Document request email prepared for {to} (dev mode)"
    return _send_email(to, subject, body)


def send_account_setup_email(employee: dict, access_list: list) -> str:
    name = employee["full_name"]
    to = employee["email"]
    subject = "Your Prismia accounts are ready"
    body = f"""
Hi {name},

Your system accounts have been set up:

{chr(10).join(f"  • {item}" for item in access_list)}

You will receive separate emails from each system with login instructions.

Prismia HR Team
"""
    if DEV_MODE:
        print(f"[DEV - ACCOUNT SETUP] To: {to}")
        print(f"[DEV - ACCOUNT SETUP] Body: {body}")
        return f"Account setup email prepared for {to} (dev mode)"
    return _send_email(to, subject, body)


def send_welcome_email(employee: dict, record: dict) -> str:
    name = employee["full_name"]
    to = employee["email"]
    job_role = employee["job_role"]
    subject = f"Welcome to Prismia, {name}!"
    body = f"""
Hi {name},

Welcome to the team! We are thrilled to have you as {job_role}.

Your accounts, equipment, and training schedule are all set up.
Please check your other emails for account login details.

See you on your first day!

Prismia HR Team
"""
    if DEV_MODE:
        print(f"[DEV - WELCOME] To: {to}")
        print(f"[DEV - WELCOME] Body: {body}")
        return f"Welcome email prepared for {to} (dev mode)"
    return _send_email(to, subject, body)


def send_rejection_email(candidate: dict) -> str:
    name = candidate["full_name"]
    to = candidate["email"]
    job_role = candidate["job_role"]
    subject = f"Your application for {job_role} at Prismia"
    body = f"""
Hi {name},

Thank you for interviewing with us for the {job_role} role.

After careful consideration, we have decided to move forward
with another candidate. We appreciate your time and wish you
the very best in your search.

Prismia HR Team
"""
    if DEV_MODE:
        print(f"[DEV - REJECTION] To: {to}")
        print(f"[DEV - REJECTION] Body: {body}")
        return f"Rejection email prepared for {to} (dev mode)"
    return _send_email(to, subject, body)