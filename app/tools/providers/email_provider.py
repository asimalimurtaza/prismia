from abc import ABC, abstractmethod
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings


class BaseEmailProvider(ABC):
    @abstractmethod
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        pass


class MockEmailProvider(BaseEmailProvider):
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        print(f"[MOCK EMAIL PROVIDER] To: {recipient} | Subject: {subject}\nBody: {body[:100]}...")
        return True


class SmtpEmailProvider(BaseEmailProvider):
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        if not settings.SMTP_EMAIL or not settings.SMTP_PASSWORD:
            print("[SMTP PROVIDER ERROR] Missing SMTP credentials")
            return False

        try:
            msg = MIMEMultipart()
            msg["Subject"] = subject
            msg["From"] = settings.SMTP_EMAIL
            msg["To"] = recipient
            msg.attach(MIMEText(body, "plain"))

            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.ehlo()
                server.starttls()
                server.login(settings.SMTP_EMAIL, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_EMAIL, [recipient], msg.as_string())
            return True
        except Exception as e:
            print(f"[SMTP PROVIDER ERROR] {str(e)}")
            return False


def get_email_provider() -> BaseEmailProvider:
    if settings.DEV_MODE or not settings.SMTP_EMAIL:
        return MockEmailProvider()
    return SmtpEmailProvider()
