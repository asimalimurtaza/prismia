from datetime import datetime
from bson import ObjectId


INTERVIEW_SCHEMA = {
    "_id": "ObjectId",

    # Reference to candidate from candidates collection
    "candidate_id": "ObjectId (ref: candidates)",

    # Reference to job from jobs collection
    "job_id": "ObjectId (ref: jobs)",

    # Google Meet link generated during scheduling
    "meet_link": "string",

    # Interview scheduled datetime
    "scheduled_at": "datetime",

    # Interview status:
    # scheduled | completed | cancelled | pending
    "status": "string",

    # Optional interviewer details
    "interviewer_email": "string",

    # Optional notes / remarks
    "notes": "string",

    # created + updated timestamps
    "created_at": "datetime",
    "updated_at": "datetime",

    # Email has been queued but not yet successfully sent
    "email_pending": "boolean",

    # Email successfully sent to candidate
    "email_sent": "boolean",

    "email_processing": "boolean"
}