"""
Email utilities for interview scheduling.
"""
import smtplib
import os
from email.mime.text import MIMEText
from typing import List, Dict


def send_interview_invitation_emails(
    selected_candidates: List[Dict],
    meet_link: str,
    scheduled_at: str
) -> str:
    """
    Send interview invitation emails to selected candidates.

    Args:
        selected_candidates (List[Dict]): List of candidate dictionaries with 'name', 'email', 'job_title'.
        meet_link (str): Google Meet link for the interview.
        scheduled_at (str): Scheduled interview time (formatted string).

    Returns:
        str: Success message.

    Raises:
        Exception: If email sending fails.
    """
    sender = os.getenv("SMTP_EMAIL")
    password = os.getenv("SMTP_PASSWORD")

    if not sender or not password:
        raise ValueError("SMTP_EMAIL or SMTP_PASSWORD environment variables not set.")

    server = smtplib.SMTP_SSL("smtp.gmail.com", 465)

    try:
        server.login(sender, password)
        print("SMTP LOGIN SUCCESS")

        for candidate in selected_candidates:
            try:
                body = f"""
    Hello {candidate['name']},

    You are shortlisted for the interview for the {candidate['job_title']} role.

    📅 Time: {scheduled_at}
    🔗 Meet Link: {meet_link}

    Best regards,  
    HR Team
    """

                msg = MIMEText(body)
                msg["Subject"] = "Interview Invitation"
                msg["From"] = sender
                msg["To"] = candidate["email"]

                server.sendmail(sender, candidate["email"], msg.as_string())
                print(f"Email SENT → {candidate['email']}")

            except Exception as e:
                print(f"FAILED for {candidate['email']}: {str(e)}")

        return "Interview invitation emails processed"

    finally:
        server.quit()
