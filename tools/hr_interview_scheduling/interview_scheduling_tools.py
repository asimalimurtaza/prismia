"""
Interview Scheduling Tools
Production-grade refactored version

Architecture:
Internal Python Functions (business logic)
        ↓
Thin @tool wrappers
        ↓
LangGraph ToolNode

This prevents:
- StructuredTool object is not callable
- tool calling tool issues
- unstable LangGraph recursion
- broken scheduling/email flow
"""

from datetime import datetime, timedelta
from typing import List, Dict

from bson import ObjectId
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from langchain_core.tools import tool

from databases.mongo_db import db
from tools.hr_interview_scheduling.internal.datetime_utils import parse_datetime
from tools.hr_interview_scheduling.internal.email_utils import (
    send_interview_invitation_emails,
)


# =========================================================
# INTERNAL HELPERS (NO @tool HERE)
# =========================================================

def _select_top_candidates(
    screened_candidates: List[Dict],
    limit: int = 2
) -> List[Dict]:
    """
    Select top shortlisted candidates based on:
    average(role_fit_score, skill_match_score)
    """

    valid_candidates = []

    for candidate in screened_candidates:
        role_score = candidate.get("role_fit_score", 0)
        skill_score = candidate.get("skill_match_score", 0)

        if role_score is None or skill_score is None:
            continue

        avg_score = (float(role_score) + float(skill_score)) / 2
        candidate["average_score"] = avg_score
        valid_candidates.append(candidate)

    ranked_candidates = sorted(
        valid_candidates,
        key=lambda x: x["average_score"],
        reverse=True
    )

    return ranked_candidates[:limit]


def _fetch_candidates_status(job_title: str) -> List[Dict]:
    """
    Pure Python business logic.
    Fetch shortlisted candidates for a job.
    """

    screenings_collection = db["screenings"]
    candidates_collection = db["candidates"]
    jobs_collection = db["jobs"]

    # Step 1: Find active job by title
    job = jobs_collection.find_one(
        {
            "title": {"$regex": job_title, "$options": "i"},
            "is_active": True
        }
    )

    if not job:
        return [{
            "error": f"No active job found with title: {job_title}"
        }]

    job_id = job["_id"]
    actual_job_title = job.get("title", job_title)

    # Step 2: Find shortlisted screenings
    screenings = list(
        screenings_collection.find({
            "job_id": job_id,
            "status": "shortlisted"
        })
    )

    top_candidates = _select_top_candidates(screenings)

    if not top_candidates:
        return [{
            "error": f"No shortlisted candidates found for job: {actual_job_title}"
        }]

    # Step 3: Fetch candidate details
    results = []

    for screening in top_candidates:
        candidate = candidates_collection.find_one({
            "_id": screening["candidate_id"]
        })

        if not candidate:
            continue

        results.append({
            "candidate_id": str(candidate["_id"]),
            "name": (
                f"{candidate.get('first_name', '')} "
                f"{candidate.get('last_name', '')}"
            ).strip(),
            "email": candidate.get("email"),
            "job_id": str(job_id),
            "job_title": actual_job_title,
        })

    if not results:
        return [{
            "error": "No valid candidate records found"
        }]

    return results


def _create_interview_meet_link(start_time: str) -> Dict:
    """
    Create real Google Meet link using Google Calendar API.
    """

    try:
        start_dt = parse_datetime(start_time)
        end_dt = start_dt + timedelta(minutes=30)

        creds = Credentials.from_authorized_user_file(
            "credentials/token.json",
            scopes=["https://www.googleapis.com/auth/calendar"]
        )

        service = build(
            "calendar",
            "v3",
            credentials=creds
        )

        event = {
            "summary": "Interview Meeting",
            "description": "Scheduled interview session",
            "start": {
                "dateTime": start_dt.isoformat(),
                "timeZone": "Asia/Karachi"
            },
            "end": {
                "dateTime": end_dt.isoformat(),
                "timeZone": "Asia/Karachi"
            },
            "conferenceData": {
                "createRequest": {
                    "requestId": f"interview-{int(start_dt.timestamp())}",
                    "conferenceSolutionKey": {
                        "type": "hangoutsMeet"
                    }
                }
            }
        }

        created_event = service.events().insert(
            calendarId="primary",
            body=event,
            conferenceDataVersion=1
        ).execute()

        meet_link = (
            created_event.get("hangoutLink")
            or created_event.get(
                "conferenceData",
                {}
            ).get(
                "entryPoints",
                [{}]
            )[0].get("uri")
        )

        if not meet_link:
            return {
                "error": "Google Meet link could not be generated"
            }

        return {
            "meet_link": meet_link,
            "event_id": created_event["id"],
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat(),
        }

    except Exception as e:
        return {
            "error": f"Google Meet creation failed: {str(e)}"
        }


def _schedule_interviews(
    scheduled_at: str,
    job_title: str,
    interviewer_email: str
) -> str:
    """
    Sequential interview scheduler:
    - 30 min slots per candidate
    - unique Google Meet per candidate
    - no overlap for interviewer
    """

    interviews_collection = db["interviews"]

    selected_candidates = _fetch_candidates_status(job_title)

    if (
        not selected_candidates
        or (len(selected_candidates) == 1 and "error" in selected_candidates[0])
    ):
        error_msg = (
            selected_candidates[0].get("error", "No candidates found")
            if selected_candidates
            else "No candidates found"
        )
        return f"Error fetching candidates: {error_msg}"

    job_id = selected_candidates[0].get("job_id")
    job_title_actual = selected_candidates[0].get("job_title", job_title)

    if not job_id:
        return "Error: job_id missing from candidate data"

    try:
        base_time = parse_datetime(scheduled_at)
    except Exception as e:
        return f"Error parsing interview time: {str(e)}"

    SLOT_DURATION = 30  # minutes

    inserted_ids = []

    for index, candidate in enumerate(selected_candidates):

        candidate_id = candidate.get("candidate_id")
        if not candidate_id:
            continue

        try:
            candidate_object_id = ObjectId(candidate_id)
            job_object_id = ObjectId(job_id)
        except Exception:
            continue

        # ⬇️ KEY CHANGE: unique time per candidate
        candidate_time = base_time + timedelta(minutes=index * SLOT_DURATION)

        # ⬇️ UNIQUE MEET per candidate
        meet_data = _create_interview_meet_link(
            candidate_time.isoformat()
        )

        if not meet_data or "error" in meet_data:
            continue

        interview_doc = {
            "candidate_id": candidate_object_id,
            "job_id": job_object_id,
            "job_title": job_title_actual,

            # unique per candidate
            "scheduled_at": candidate_time,
            "meet_link": meet_data["meet_link"],

            "status": "scheduled",
            "interviewer_email": interviewer_email,

            # important for debugging + UI
            "slot_index": index,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

        result = interviews_collection.insert_one(interview_doc)
        inserted_ids.append(str(result.inserted_id))

    if not inserted_ids:
        return "No valid candidates could be scheduled."

    return (
        f"Scheduled {len(inserted_ids)} interviews successfully.\n"
        f"Each interview is 30 minutes apart.\n"
        f"Interview IDs: {inserted_ids}"
    )


def _send_interview_emails() -> str:
    """
    Read interviews collection and send emails.
    """

    interviews_collection = db["interviews"]
    candidates_collection = db["candidates"]

    scheduled_interviews = list(
        interviews_collection.find({
            "status": "scheduled",
            "$or": [
                {"email_sent": False},
                {"email_sent": {"$exists": False}}
            ]
        })
    )

    if not scheduled_interviews:
        return "No scheduled interviews found."

    emails_sent = 0
    skipped = 0

    for interview in scheduled_interviews:
        try:
            candidate_id = interview.get("candidate_id")
            interviewer_email = interview.get("interviewer_email")
            meet_link = interview.get("meet_link")
            scheduled_at = interview.get("scheduled_at")
            job_title = interview.get("job_title", "Interview")

            if not candidate_id or not interviewer_email:
                skipped += 1
                continue

            # candidate_id may already be ObjectId
            if isinstance(candidate_id, str):
                candidate_id = ObjectId(candidate_id)

            candidate = candidates_collection.find_one({
                "_id": candidate_id
            })

            if not candidate:
                skipped += 1
                continue

            candidate_name = (
                f"{candidate.get('first_name', '')} "
                f"{candidate.get('last_name', '')}"
            ).strip()

            candidate_email = candidate.get("email")

            if not candidate_email:
                skipped += 1
                continue

            # Candidate email
            send_interview_invitation_emails(
                selected_candidates=[
                    {
                        "name": candidate_name,
                        "email": candidate_email,
                        "job_title": job_title
                    }
                ],
                meet_link=meet_link,
                scheduled_at=str(scheduled_at)
            )

            # Interviewer email
            send_interview_invitation_emails(
                selected_candidates=[
                    {
                        "name": "Interviewer",
                        "email": interviewer_email,
                        "job_title": f"Interview with {candidate_name}"
                    }
                ],
                meet_link=meet_link,
                scheduled_at=str(scheduled_at)
            )

            interviews_collection.update_one(
                {"_id": interview["_id"]},
                {
                    "$set": {
                        "email_sent": True,
                        "email_sent_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow(),
                    }
                }
            )

            emails_sent += 1

        except Exception:
            skipped += 1
            continue

    return (
        f"Interview emails processed successfully. "
        f"Emails sent for {emails_sent} interviews. "
        f"Skipped: {skipped}."
    )


# =========================================================
# TOOL WRAPPERS (THIN ONLY)
# =========================================================

@tool
def fetch_candidates_status(job_title: str) -> List[Dict]:
    """
    Fetch shortlisted candidates for a given job title.
    """
    return _fetch_candidates_status(job_title)


@tool
def create_interview_meet_link(start_time: str) -> Dict:
    """
    Generate real Google Meet link for interview.
    """
    return _create_interview_meet_link(start_time)


@tool
def schedule_interviews(
    scheduled_at: str,
    job_title: str,
    interviewer_email: str = "mo.asim.murtaza@gmail.com"
) -> str:
    """
    Schedule interviews for shortlisted candidates.
    """
    return _schedule_interviews(
        scheduled_at=scheduled_at,
        job_title=job_title,
        interviewer_email=interviewer_email
    )


@tool
def send_interview_emails() -> str:
    """
    Send interview invitation emails for scheduled interviews.
    """
    return _send_interview_emails()