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

def get_resume_metadata(email: str):
    """
    Retrieve resume metadata from MongoDB by email.
    Args:
        email: The unique email of the sender from whom the resume was received. This is used to identify the correct resume metadata record in the database.
    Returns:
        The resume metadata record or None if not found

        """
    doc = db.resumes.find_one({"received_from": email})
    if not doc:
        raise ValueError("Resume not found.")
    return {
        "_id": doc.get("_id"),
        "file_name": doc.get("file_name"),
        "storage_path": doc.get("storage_path"),
        "received_from": doc.get("received_from"),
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
    doc = db.resume_embeddings.find_one(
        {"resume_id": resume_id},
        {"embedding": 1}
    )
    if not doc or "embedding" not in doc:
        raise ValueError("Embedding missing for resume.")
    return doc["embedding"]


def save_update_score_to_db(candidate_id: str, rb_score: float, llm_score: float):
    """
    Save or update candidate scores in MongoDB.
    Args:
        db: A pymongo.Database instance
        candidate_id: The unique ID of the candidate
        rb_score: Rule-based score
        llm_score: LLM-based score
    """
    final_score = round((rb_score * 0.4) + (llm_score * 0.6), 2)
    record = {
        "candidate_id": candidate_id,
        "score": final_score,
        "updated_at": datetime.utcnow()
    }

    # Upsert into 'candidate_scores' collection
    db.candidates.update_one(
        {"candidate_id": candidate_id},
        {"$set": record},
        upsert=True
    )
    return record