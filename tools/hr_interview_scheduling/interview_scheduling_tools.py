"""
Interview scheduling tools for HR agent.
Orchestrates fetching candidates, selecting top candidates, creating interview links, 
scheduling interviews, and sending invitation emails.
"""
from langchain_core.tools import tool
from datetime import timedelta, datetime
from databases.mongo_db import db
from tools.hr_interview_scheduling.internal.datetime_utils import parse_datetime
from tools.hr_interview_scheduling.internal.email_utils import send_interview_invitation_emails
from bson import ObjectId
from typing import List, Dict


@tool
def  fetch_candidates_status(job_id: str) -> List[Dict]:
    """
    Fetch shortlisted candidates (name + email) for a given job_id.
    """

    screenings_collection = db["screenings"]
    candidates_collection = db["candidates"]
    job_id = "85f1c3c3c3c3c3c3c3c3c3c1"
    try:
        job_object_id = ObjectId(job_id)
    except Exception:
        return []

    results = []

    # 1️⃣ Query screenings directly
    screenings = screenings_collection.find({
        "job_id": job_object_id,
        "status": "shortlisted"
    })

    top_screened_resumes = select_top_candidates(screenings)

    # 2️⃣ Fetch candidates
    for s in top_screened_resumes:
        candidate = candidates_collection.find_one({
            "_id": s["candidate_id"]
        })

        if not candidate:
            continue


        results.append({
            "candidate_id": str(candidate["_id"]),
            "name": f"{candidate.get('first_name', '')} {candidate.get('last_name', '')}",
            "email": candidate.get("email")
        })
    print(f"Fetched {len(results)} shortlisted candidates for job_id {job_id}")

    return results


def select_top_candidates(screened_candidates: List[Dict], limit: int = 2) -> List[Dict]:
    """
    Utility function to select top N candidates from screened candidates.

    It filters only shortlisted candidates having both:
    - role_fit_score
    - skill_match_score

    Then ranks them using average score:
        (role_fit_score + skill_match_score) / 2

    Args:
        screened_candidates (List[Dict]):
            List of candidate dictionaries from MongoDB screenings.

        limit (int):
            Number of top candidates to return.
            Default = 5

    Returns:
        List[Dict]:
            Top ranked candidates
    """

    valid_candidates = []

    for candidate in screened_candidates:
        role_score = candidate.get("role_fit_score", 0)
        skill_score = candidate.get("skill_match_score", 0)

        # skip invalid scores
        if role_score is None or skill_score is None:
            continue

        avg_score = (float(role_score) + float(skill_score)) / 2

        candidate["average_score"] = avg_score
        valid_candidates.append(candidate)

    # Sort descending by average score
    ranked_candidates = sorted(
        valid_candidates,
        key=lambda x: x["average_score"],
        reverse=True
    )

    return ranked_candidates[:limit]


@tool
def create_interview_meet_link(start_time: str) -> dict:
    """
    Generate a mock Google Meet link for interview.
    
    Converts natural language datetime strings into real datetime objects
    and returns a 30-minute meeting window.
    
    Args:
        start_time (str): Natural language start time (e.g., "tomorrow 3pm", "next Monday 10am").
    
    Returns:
        dict: Meeting details with meet_link, event_id, start_time, end_time.
              If parsing fails, returns {"error": error_message}.
    """
    try:
        start_dt = parse_datetime(start_time)
        end_dt = start_dt + timedelta(minutes=30)

        return {
            "meet_link": "https://meet.mock/interview123",
            "event_id": "mock_event_123",
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat()
        }
    except ValueError as e:
        return {"error": str(e)}

@tool
def schedule_interviews(
    selected_candidates: List[Dict],
    scheduled_at: str,
    interviewer_email: str = "mo.asim.murtaz@gmail.com"
) -> str:
    """
    Create interview records in MongoDB interviews collection.

    Stores:
    - candidate_id
    - meet_link
    - scheduled_at
    - status
    - interviewer_email
    - created_at
    - updated_at

    Args:
        selected_candidates (List[Dict]):
            Output from fetch_candidates_status/select_top_candidates

        scheduled_at (str):
            Natural language datetime string
            Example:
                "tomorrow 3pm"
                "next Monday 10am"

        interviewer_name (str):
            Name of interviewer

    Returns:
        str: Success or error message
    """

    interviews_collection = db["interviews"]

    try:
        # Parse date
        scheduled_dt = parse_datetime(scheduled_at)

        # Generate mock meet link once
        meet_data = create_interview_meet_link.invoke({
            "start_time": scheduled_at
        })

        if "error" in meet_data:
            return f"Error generating meet link: {meet_data['error']}"

        inserted_ids = []

        for candidate in selected_candidates:
            candidate_id = candidate.get("candidate_id")

            if not candidate_id:
                continue

            try:
                candidate_object_id = ObjectId(candidate_id)
            except Exception:
                continue

            interview_doc = {
                "candidate_id": candidate_object_id,
                "meet_link": meet_data["meet_link"],
                "scheduled_at": scheduled_dt,
                "status": "scheduled",
                "interviewer_email": interviewer_email,
                "notes": "",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }

            result = interviews_collection.insert_one(interview_doc)
            inserted_ids.append(str(result.inserted_id))

        if not inserted_ids:
            return "No valid candidates found for interview scheduling."

        return (
            f"Scheduled interviews for {len(inserted_ids)} candidates.\n"
            f"Meet Link: {meet_data['meet_link']}\n"
            f"Interview IDs: {inserted_ids}"
        )

    except Exception as e:
        return f"Error scheduling interviews: {str(e)}"

# @tool
# def send_interview_emails(
#     selected_candidates: List[Dict],
#     meet_link: str,
#     scheduled_at: str
# ) -> str:
#     """
#     Send interview invitation emails to selected candidates.
#
#     Sends personalized email invitations with meeting link and scheduled time.
#
#     Args:
#         selected_candidates (List[Dict]): List of candidates with 'name', 'email', 'job_title'.
#         meet_link (str): Google Meet link to include in email.
#         scheduled_at (str): Scheduled interview time (formatted string).
#
#     Returns:
#         str: Success message or error message.
#     """
#     try:
#         return send_interview_invitation_emails(selected_candidates, meet_link, scheduled_at)
#     except Exception as e:
#         return f"Error: Failed to send interview emails: {str(e)}"

@tool
def send_interview_emails() -> str:
    """
    Read interviews collection, find all scheduled interviews,
    fetch candidate email using candidate_id,
    and send interview invitation emails to:
    1. Candidate
    2. Interviewer (directly using stored interviewer_email)

    Assumption:
    - interviewer_email is stored directly inside interviews collection

    Returns:
        str: Success or error message
    """

    try:
        interviews_collection = db["interviews"]
        candidates_collection = db["candidates"]

        # Fetch all scheduled interviews
        scheduled_interviews = list(
            interviews_collection.find({
                "status": "scheduled"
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

                # ----------------------------
                # Fetch Candidate Details
                # ----------------------------
                candidate = candidates_collection.find_one({
                    "_id": ObjectId(candidate_id)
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

                # ----------------------------
                # Send Email to Candidate
                # ----------------------------
                candidate_payload = [
                    {
                        "name": candidate_name,
                        "email": candidate_email,
                        "job_title": job_title
                    }
                ]

                send_interview_invitation_emails(
                    selected_candidates=candidate_payload,
                    meet_link=meet_link,
                    scheduled_at=str(scheduled_at)
                )

                # ----------------------------
                # Send Email to Interviewer
                # ----------------------------
                interviewer_payload = [
                    {
                        "name": "Interviewer",
                        "email": interviewer_email,
                        "job_title": f"Interview with {candidate_name}"
                    }
                ]

                send_interview_invitation_emails(
                    selected_candidates=interviewer_payload,
                    meet_link=meet_link,
                    scheduled_at=str(scheduled_at)
                )

                # ----------------------------
                # Update Interview Status
                # ----------------------------
                interviews_collection.update_one(
                    {"_id": interview["_id"]},
                    {
                        "$set": {
                            "email_sent": True,
                            "email_sent_at": datetime.utcnow()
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

    except Exception as e:
        return f"Error: Failed to send interview emails: {str(e)}"