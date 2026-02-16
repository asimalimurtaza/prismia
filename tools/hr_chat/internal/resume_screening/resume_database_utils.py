from uuid import uuid4
from datetime import datetime

import bson

from databases.mongo_db import db
import os

LOCAL_RESUME_DIR = "resumes"

def save_to_local(filename: str, data: bytes) -> str:
    """Save file to ./resumes directory."""
    os.makedirs(LOCAL_RESUME_DIR, exist_ok=True)

    file_path = os.path.join(LOCAL_RESUME_DIR, filename)

    with open(file_path, "wb") as f:
        f.write(data)

    return file_path

def save_resume_metadata(file_path: str, filename: str, email: str):
    """
    Save resume metadata into MongoDB.
    Args:
        file_path: Path where the file is stored
        filename: Original file name
        email: Sender's email
    """

    resume_id = str(bson.ObjectId())

    record = {
        "candidate_email": email,
        "resume_id": resume_id,
        "file_name": filename,
        "storage_path": file_path,
        "status": "received",  # you can use this field to track processing status (e.g., received, parsed, scored)
        "created_at": datetime.utcnow()
    }

    # Insert into 'resumes' collection
    db.resumes.insert_one(record)

    return record

def get_resume_metadata(email: str):
    """
    Retrieve resume metadata from MongoDB by email.
    Args:
        email: The unique email of the sender from whom the resume was received. This is used to identify the correct resume metadata record in the database.
    Returns:
        The resume metadata records or None if not found

        """
    doc = db.resumes.find_one({"candidate_email": email})
    if not doc:
        raise ValueError("Resume not found.")
    return {
        "file_name": doc.get("file_name"),
        "storage_path": doc.get("storage_path"),
        "candidate_email": doc.get("candidate_email"),
        "raw_resume_json": doc.get("raw_resume_json") or {},  # Return empty dict if not present
        "status": doc.get("status"),
        "chunks": doc.get("chunks") or []  # Return empty list if not present
    }

def get_resume_embeddings(resume_id: str):
    """
    Retrieve resume embeddings from MongoDB by resume ID.
    Args:
        db: A pymongo.Database instance
        resume_id: The unique ID of the resume metadata record
    Returns:
        The resume embedding record or None if not found
    """
    doc = db.resumes.find_one(
        {"resume_id": resume_id},
        {"embedding": 1}
    )
    if not doc or "embedding" not in doc:
        raise ValueError("Embedding missing for resume.")
    return doc["embedding"]


def save_update_score_to_db(email: str, rb_score: float, llm_score: float):
    """
    Save or update candidate scores in MongoDB.
    Args:
        db: A pymongo.Database instance
        email: email of the candidate, used to identify the candidate record in the database
        rb_score: Rule-based score
        llm_score: LLM-based score
    """
    final_score = round((rb_score * 0.4) + (llm_score * 0.6), 2)


    # update the candidate record with the new scores and timestamp. If the record doesn't exist, it will be created
    db.resumes.update_one(
        {"candidate_email": email},
        {
            "$set": {
                "rule_based_score": rb_score,
                "llm_based_score": llm_score,
                "final_score": final_score,
                "status": "scored",  # you can use this field to track processing status (e.g., received, parsed, scored)
                "updated_at": datetime.utcnow()

            }
        },
        upsert=True
    )

    return final_score


def get_candidate_emails_rec():
    """
    Retrieve all candidate emails from MongoDB whose status is received. This function is useful for identifying which resumes are stored in the database and can be processed for parsing, embedding, and scoring.
    Args:
        db: A pymongo.Database instance
    Returns:
        A list of candidate emails.
    """
    resumes = db.resumes.find({"status": "received"}, {"candidate_email": 1, "_id": 0})
    emails = [resume["candidate_email"] for resume in resumes]
    return emails

def get_candidate_emails_par():
    """
    Retrieve all candidate emails from MongoDB whose status is received. This function is useful for identifying which resumes are stored in the database and can be processed for parsing, embedding, and scoring.
    Args:
        db: A pymongo.Database instance
    Returns:
        A list of candidate emails.
    """
    resumes = db.resumes.find({"status": "parsed"}, {"candidate_email": 1, "_id": 0})
    emails = [resume["candidate_email"] for resume in resumes]
    return emails