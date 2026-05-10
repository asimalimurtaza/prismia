import time
from datetime import datetime, timezone
from databases.mongo_db import db
from tools.hr_interview_scheduling.interview_scheduling_tools import _send_interview_emails


def process_pending_emails():

    interviews_collection = db["interviews"]

    interviews = list(
        interviews_collection.find({
            "status": "scheduled",
            "email_pending": True,
            "email_sent": False
        })
    )

    if not interviews:
        print("No pending interview emails.")
        return

    print(f"Found {len(interviews)} interviews for email sending.")

    result = _send_interview_emails()
    print("Email Result:", result)


def run_worker():

    print("Email Worker Started...")

    while True:
        try:
            process_pending_emails()
        except Exception as e:
            print("Email worker error:", str(e))

        time.sleep(30)


if __name__ == "__main__":
    run_worker()