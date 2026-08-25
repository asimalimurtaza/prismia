from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from app.core.database.postgres import get_db
from app.core.database.mongo import candidates_collection, resumes_collection
from app.core.utils.file_parser import parse_files
from app.core.utils.csv_parser import parse_candidates_csv
from app.models.db_models import Candidate
from app.models.schemas import CandidateResponse

router = APIRouter(prefix="/candidates", tags=["Candidate Management"])


@router.get("/", response_model=List[CandidateResponse])
def list_candidates(db: Session = Depends(get_db)):
    cands = db.query(Candidate).all()
    return cands


@router.post("/upload")
async def upload_candidates(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported for candidate bulk upload.")

    file_bytes = await file.read()

    try:
        candidates_data = parse_candidates_csv(file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    inserted_records = []
    for cand in candidates_data:
        full_name = cand.get("full_name", cand.get("name", "Unknown"))
        parts = full_name.split(" ", 1)
        first_name = cand.get("first_name", parts[0])
        last_name = cand.get("last_name", parts[1] if len(parts) > 1 else "")
        email = cand.get("email", "")
        phone = cand.get("phone", "")

        new_cand = Candidate(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            status="active"
        )
        db.add(new_cand)
        db.commit()
        db.refresh(new_cand)

        mongo_doc = {
            "postgres_id": new_cand.id,
            "full_name": f"{first_name} {last_name}".strip(),
            "email": email,
            "phone": phone,
            "raw_data": cand,
            "created_at": datetime.utcnow()
        }
        candidates_collection.insert_one(mongo_doc)
        inserted_records.append(new_cand.id)

    return {
        "count": len(inserted_records),
        "candidate_ids": inserted_records,
        "status": "ok",
    }


@router.post("/upload-documents")
async def upload_resume_documents(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith((".csv", ".pdf", ".docx")):
        raise HTTPException(status_code=400, detail="Only CSV, PDF, or DOCX files allowed")

    file_bytes = await file.read()

    try:
        content = parse_files(file_bytes, filename=filename)
        resumes_collection.insert_one({
            "filename": filename,
            "parsed_content": content,
            "created_at": datetime.utcnow()
        })
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"status": "success", "file": filename, "content": content}
