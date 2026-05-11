from fastapi import APIRouter, UploadFile, File, HTTPException
from starlette.responses import JSONResponse
from utils.csv_parser import parse_candidates_csv
from utils.any_file_parser import parse_files

router = APIRouter(prefix="/hr_onboarding", tags=["HR"])

@router.post("/upload-candidates")
async def upload_candidates(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")

    file_bytes = await file.read()

    try:
        candidates = parse_candidates_csv(file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    inserted = []

    return {
        "count": len(inserted),
        "status": "ok",
    }


@router.post("/upload-files")
async def upload_files(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv" or ".pdf" or ".docx"):
        raise HTTPException(status_code=400, detail="Only CSV, PDF or Docx files allowed")

    file_bytes = await file.read()

    try:
        content = parse_files(file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return JSONResponse(status_code=200, content=content)