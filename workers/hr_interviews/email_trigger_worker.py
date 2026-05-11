import time
from datetime import datetime, timezone

from databases.mongo_db import db
from tools.hr_interview_scheduling.interview_scheduling_tools import _send_interview_emails


def process_pending_emails():
    interviews_collection = db["interviews"]

    pending = list(
        interviews_collection.find({
            "status": "scheduled",
            "email_pending": True,
            "email_sent": False,
            "email_processing": {"$ne": True}
        })
    )

    if not pending:
        print("No pending interview emails found.")
        return

    print(f"Found {len(pending)} pending interview emails.")

    for interview in pending:
        try:
            interview_id = interview["_id"]

            print(f"Processing email for interview: {interview_id}")

            # LOCK record first
            lock_result = interviews_collection.update_one(
                {
                    "_id": interview_id,
                    "email_processing": {"$ne": True}
                },
                {
                    "$set": {
                        "email_processing": True,
                        "updated_at": datetime.now(timezone.utc)
                    }
                }
            )

            if lock_result.modified_count == 0:
                print(f"Skipped already processing: {interview_id}")
                continue

            # Process ONLY this interview
            result = _send_interview_emails(interview)

            print("Email Worker Result:", result)

        except Exception as e:
            print(f"Email worker error for {interview.get('_id')}: {str(e)}")


def run_worker():
    print("Interview Email Worker Started...")

    while True:
        try:
            process_pending_emails()
        except Exception as e:
            print(f"Email worker loop error: {str(e)}")

        time.sleep(20)


if __name__ == "__main__":
    run_worker()