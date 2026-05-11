# interview_trigger_worker.py

"""
Trigger-based Interview Scheduling Worker
"""

import time
from datetime import datetime, timezone
from tools.hr_interview_scheduling.internal.datetime_utils import parse_datetime
from bson import ObjectId

from databases.mongo_db import db
from langchain_core.messages import HumanMessage
from workflows.interview_scheduling_workflows.interview_scheduling_workflow import (
    interview_workflow_app,
    InterviewWorkflowState
)


def process_shortlisted_candidates():

    screening_collection = db["screenings"]
    jobs_collection = db["jobs"]
    candidates_collection = db["candidates"]

    candidates = list(
        screening_collection.find({
            "status": "shortlisted",
            "interview_scheduled": {"$ne": True}
        })
    )

    if not candidates:
        print("No new shortlisted candidates found.")
        return

    print(f"Found {len(candidates)} shortlisted candidates.")

    for candidate in candidates:
        try:
            candidate_id = candidate.get("candidate_id")
            job_id = candidate.get("job_id")

            # ----------------------------
            # 1. Fetch candidate details
            # ----------------------------
            candidate_record = candidates_collection.find_one({
                "_id": ObjectId(candidate_id) if not isinstance(candidate_id, ObjectId) else candidate_id
            })

            if not candidate_record:
                print(f"Candidate not found: {candidate_id}")
                continue

            candidate_email = candidate_record.get("email")

            if not candidate_email:
                print(f"Email missing for candidate: {candidate_id}")
                continue

            # ----------------------------
            # 2. Fetch job details
            # ----------------------------
            job = jobs_collection.find_one({
                "_id": ObjectId(job_id) if not isinstance(job_id, ObjectId) else job_id
            })

            if not job:
                print(f"No job found for job_id: {job_id}")
                continue

            job_title = job.get("title", "Interview")

            print(f"Processing candidate: {candidate_email} | Job: {job_title}")

            # ----------------------------
            # 3. Prepare payload
            # ----------------------------
            selected_candidates = [{
                "candidate_id": str(candidate_id),
                "email": candidate_email,
                "job_title": job_title
            }]

            scheduled_at = parse_datetime("tomorrow 3pm").isoformat()

            # ----------------------------
            # 4. Trigger scheduling tool
            # ----------------------------
            initial_state = InterviewWorkflowState({
                "session_id": f"trigger_{str(candidate['_id'])}",
                "messages": [
                    HumanMessage(content=f"""
                    INTERVIEW_TRIGGER

                    candidate_id: {candidate_id}
                    candidate_email: {candidate_email}
                    job_title: {job_title}
                    scheduled_at: {scheduled_at}

                    IMPORTANT:
                    Schedule interview ONLY for this candidate.
                    Do not fetch other candidates.
                    Do not schedule top-ranked candidates.
                    Use only this provided candidate.
                    """)
                ]
            })

            result = interview_workflow_app.invoke(initial_state)

            print("Workflow Result:", result)

            # ----------------------------
            # 5. Mark as processed
            # ----------------------------
            if result and "error" not in str(result).lower():

                screening_collection.update_one(
                    {"_id": candidate["_id"]},
                    {
                        "$set": {
                            "interview_scheduled": True,
                            "interview_scheduled_at": datetime.now(timezone.utc),
                            "updated_at": datetime.now(timezone.utc)
                        }
                    }
                )

                print(f"Candidate marked scheduled: {candidate_email}")

            else:
                print(f"Scheduling failed: {candidate_email}")

        except Exception as e:
            print(f"Worker error for candidate {candidate.get('_id')}: {str(e)}")


def run_worker():

    print("Interview Trigger Worker Started...")

    while True:
        try:
            process_shortlisted_candidates()

        except Exception as e:
            print(f"Worker loop error: {str(e)}")

        time.sleep(30)


if __name__ == "__main__":
    run_worker()