# internal/db_utils.py
from uuid import uuid4
from datetime import datetime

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
