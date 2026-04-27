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

# rest of your code stays exactly the same...


def send_welcome_email(employee: dict) -> str:
    name = employee["full_name"]
    to = employee["email"]
    dept = employee["department"]
    start = employee["start_date"]

    subject = f"Welcome to Prismia, {name}!"
    body = f"""
Hi {name},

Welcome to the team! We're thrilled to have you joining us in {dept}.
Your start date is {start}. Your onboarding coordinator will reach out
with next steps, system access, and your assigned buddy.

Prismia HR Team
"""

    if DEV_MODE:
        print(f"  [DEV] Email would be sent to: {to}")
        print(f"  [DEV] Subject: {subject}")
        print(f"  [DEV] Body: {body}")
        return f"Welcome email prepared for {to} (not sent in dev mode)"

    # validate credentials are set
    if not SMTP_EMAIL or not SMTP_PASSWORD:
        return "Email failed: SMTP_EMAIL or SMTP_PASSWORD not set in .env"

    try:
        # build email
        msg = MIMEMultipart()
        msg["Subject"] = subject
        msg["From"] = SMTP_EMAIL
        msg["To"] = to
        msg.attach(MIMEText(body, "plain"))

        # send via Gmail SMTP
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()          # encrypt the connection
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.sendmail(SMTP_EMAIL, [to], msg.as_string())

        return f"Welcome email sent to {to}"

    except smtplib.SMTPAuthenticationError:
        return "Email failed: wrong SMTP credentials — check SMTP_EMAIL and SMTP_PASSWORD in .env"
    except smtplib.SMTPException as e:
        return f"Email failed for {to}: {e}"