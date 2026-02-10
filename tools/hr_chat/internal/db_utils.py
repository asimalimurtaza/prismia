from uuid import uuid4
from datetime import datetime

from databases.mongo_db import db


def save_resume_metadata(db, file_path: str, filename: str, email: str):
    """
    Save resume metadata into MongoDB.
    Args:
        db: A pymongo.Database instance
        file_path: Path where the file is stored
        filename: Original file name
        email: Sender's email
    """
    record = {
        "_id": str(uuid4()),  # MongoDB usually uses '_id'
        "file_name": filename,
        "storage_path": file_path,
        "received_from": email,
        "created_at": datetime.utcnow()
    }

    # Insert into 'resumes' collection
    db.resumes.insert_one(record)

    return record

def get_resume_metadata(resume_id: str):
    """
    Retrieve resume metadata from MongoDB by resume ID.
    Args:
        db: A pymongo.Database instance
        resume_id: The unique ID of the resume metadata record
    Returns:
        The resume metadata record or None if not found

        """
    return db.resumes.find_one({"_id": resume_id})

def get_resume_embeddings(resume_id: str):
    """
    Retrieve resume embeddings from MongoDB by resume ID.
    Args:
        db: A pymongo.Database instance
        resume_id: The unique ID of the resume metadata record
    Returns:
        The resume embedding record or None if not found
    """
    return db.resume_embeddings.find_one({"resume_id": resume_id})


def save_update_score_to_db(candidate_id: str, rb_score: float, llm_score: float):
    """
    Save or update candidate scores in MongoDB.
    Args:
        db: A pymongo.Database instance
        candidate_id: The unique ID of the candidate
        rb_score: Rule-based score
        llm_score: LLM-based score
    """
    record = {
        "candidate_id": candidate_id,
        "score": rb_score + llm_score,
        "updated_at": datetime.utcnow()
    }

    # Upsert into 'candidate_scores' collection
    db.candidate_scores.update_one(
        {"candidate_id": candidate_id},
        {"$set": record},
        upsert=True
    )