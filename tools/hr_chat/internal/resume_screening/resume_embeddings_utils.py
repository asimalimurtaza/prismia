from sentence_transformers import SentenceTransformer
from databases.mongo_db import db
from tools.hr_chat.internal.resume_screening.resume_json_validation import validate_resume
from datetime import datetime
import os

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")
if not EMBEDDING_MODEL:
    raise ValueError("EMBEDDING_MODEL is not set.")

model = SentenceTransformer(EMBEDDING_MODEL)


def store_resume_embedding(json_data: str, email: str) -> str:
    # Validate JSON
    data = validate_resume(json_data)

    # Build chunk list
    chunks = []

    # SUMMARY
    if "summary" in data and data["summary"]:
        chunks.append({
            "section": "summary",
            "text": data["summary"],
            "embedding": model.encode(data["summary"]).tolist()
        })

    # SKILLS
    if "skills" in data and isinstance(data["skills"], list):
        skill_text = ", ".join(data["skills"])
        chunks.append({
            "section": "skills",
            "text": skill_text,
            "embedding": model.encode(skill_text).tolist()
        })

    # EXPERIENCE
    if "experience" in data and isinstance(data["experience"], list):
        for exp in data["experience"]:
            text = f"{exp.get('job_title', '')} at {exp.get('company', '')}. {exp.get('description', '')}"
            chunks.append({
                "section": "experience",
                "text": text,
                "embedding": model.encode(text).tolist()
            })

    # PROJECTS
    if "projects" in data and isinstance(data["projects"], list):
        for proj in data["projects"]:
            text = f"{proj.get('name', '')}: {proj.get('description', '')}"
            chunks.append({
                "section": "projects",
                "text": text,
                "embedding": model.encode(text).tolist()
            })

    # EDUCATION
    if "education" in data and isinstance(data["education"], list):
        for edu in data["education"]:
            text = f"{edu.get('degree', '')}, {edu.get('institution', '')}, {edu.get('year', '')}"
            chunks.append({
                "section": "education",
                "text": text,
                "embedding": model.encode(text).tolist()
            })

    # Store everything in MongoDB
    db.resumes.update_one(
        {"candidate_email": email},
        {
            "$set": {
                "chunks": chunks,
                "raw_resume_json": data,
                "status": "parsed",
                "updated_at": datetime.utcnow()
            }
        },
        upsert=True
    )
    return "Resume processed and stored successfully."

def embed_text(text: str):
    return model.encode(text).tolist()