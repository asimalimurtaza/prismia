from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime
import threading
from models.hr_onboarding.employee_model import (
    get_hired_candidates,
    get_rejected_candidates,
    get_candidate_by_id,
)
from models.hr_onboarding.onboarding_record_model import (
    create_onboarding_record,
    update_onboarding_record,
    get_onboarding_record,
)
from tools.hr_onboarding.internal.validator import validate_hired_employee
from tools.hr_onboarding.internal.email_utils import (
    send_welcome_email,
    send_rejection_email,
)
from databases.mongo_db import db

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


# ── helpers ───────────────────────────────────────────────────────────────────

def _calculate_progress(record: dict) -> int:
    if record.get("onboarding_status") == "completed":
        return 100
    fields = {
        "access_list":      record.get("access_list", []),
        "equipment_list":   record.get("equipment_list", []),
        "training_plan":    record.get("training_plan", []),
        "initial_tasks":    record.get("initial_tasks", []),
        # documents only count when actually submitted by candidate
        "documents_collected": [] if not record.get("documents_submitted_by_candidate")
                                else record.get("documents_collected", []),
    }
    done = sum(1 for v in fields.values() if v)
    return round((done / len(fields)) * 100)


def _run_sequential_onboarding(candidate_id: str, employee: dict, job_role: str):
    """
    Runs all Phase 1 onboarding tools directly in sequence.
    No LLM involved in sequencing — guaranteed order, no loops.
    """
    print(f"[ONBOARDING] Starting Phase 1 for {employee['full_name']}")

    from tools.hr_onboarding.onboarding_tools import (
        create_employee_onboarding_record,
        setup_accounts_and_access,
        assign_equipment,
        schedule_training_and_orientation,
        assign_initial_tasks,
        request_documents_from_candidate,
        send_rejection_emails,
        track_onboarding_progress,
    )

    try:
        # step 1 — check current progress
        print(f"[STEP 1] Checking progress for {candidate_id}")
        progress = track_onboarding_progress.invoke({"candidate_id": candidate_id})
        print(f"[STEP 1] {progress}")

        # step 2 — create onboarding record
        print(f"[STEP 2] Creating onboarding record")
        result = create_employee_onboarding_record.invoke({"employee": {
            "candidate_id": candidate_id,
            "full_name": employee["full_name"],
            "email": employee["email"],
            "job_role": employee["job_role"],
            "decision": "hired",
        }})
        print(f"[STEP 2] {result}")

        # step 3 — setup accounts
        print(f"[STEP 3] Setting up accounts")
        result = setup_accounts_and_access.invoke({"candidate_id": candidate_id})
        print(f"[STEP 3] {result}")

        # step 4 — assign equipment
        print(f"[STEP 4] Assigning equipment")
        result = assign_equipment.invoke({"candidate_id": candidate_id})
        print(f"[STEP 4] {result}")

        # step 5 — schedule training
        print(f"[STEP 5] Scheduling training")
        result = schedule_training_and_orientation.invoke({"candidate_id": candidate_id})
        print(f"[STEP 5] {result}")

        # step 6 — assign tasks
        print(f"[STEP 6] Assigning initial tasks")
        result = assign_initial_tasks.invoke({"candidate_id": candidate_id})
        print(f"[STEP 6] {result}")

        # step 7 — request documents
        print(f"[STEP 7] Sending document request email")
        result = request_documents_from_candidate.invoke({"candidate_id": candidate_id})
        print(f"[STEP 7] {result}")

        # step 8 — send rejection emails
        print(f"[STEP 8] Sending rejection emails for {job_role}")
        result = send_rejection_emails.invoke({"job_role": job_role})
        print(f"[STEP 8] {result}")

        print(f"[ONBOARDING] Phase 1 complete for {employee['full_name']}")

    except Exception as e:
        print(f"[ONBOARDING ERROR] {employee['full_name']}: {e}")
        import traceback
        traceback.print_exc()


def _run_phase2_sequential(candidate_id: str, employee: dict):
    """Phase 2 — sends welcome email when candidate submits documents."""

    print(f"[PHASE 2] Documents received for {employee['full_name']}")

    try:
        # IMPORTANT: fetch latest DB record
        record = get_onboarding_record(candidate_id)

        if not record:
            print(f"[PHASE 2 ERROR] Record not found")
            return

        result = send_welcome_email(employee, record)

        print(f"[PHASE 2] {result}")

        # IMPORTANT: update FINAL completed state
        update_onboarding_record(
            candidate_id,
            {
                "onboarding_status": "completed",
                "welcome_sent_at": datetime.utcnow(),
                "completed_at": datetime.utcnow(),
            }
        )

        print(f"[PHASE 2] Onboarding completed for {employee['full_name']}")

    except Exception as e:
        print(f"[PHASE 2 ERROR] {e}")


def _send_welcome_background(candidate_id: str, employee: dict, record: dict):
    """Sends welcome email in background."""
    try:
        send_welcome_email(employee, record)
        update_onboarding_record(
            candidate_id,
            {
                "onboarding_status": "completed",
                "welcome_sent_at": datetime.utcnow(),
                "completed_at": datetime.utcnow(),
            }
        )
    except Exception as e:
        print(f"[WELCOME EMAIL ERROR] candidate {candidate_id}: {e}")


# ── GET endpoints ─────────────────────────────────────────────────────────────

@router.get("/hired")
def get_hired(job_role: str = None):
    employees = get_hired_candidates(job_role)
    return {"employees": employees}


@router.get("/rejected")
def get_rejected(job_role: str = None):
    candidates = get_rejected_candidates(job_role)
    return {"candidates": candidates}


@router.get("/all-records")
def get_all_records():
    records = list(
    db["onboarding_records"]
    .find()
    .sort("created_at", -1)
)
    for r in records:
        r["_id"] = str(r["_id"])
        r["candidate_id"] = str(r["candidate_id"])
    return {"records": records}


@router.get("/record/{candidate_id}")
def get_record(candidate_id: str):
    record = get_onboarding_record(candidate_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    record["_id"] = str(record["_id"])
    record["candidate_id"] = str(record["candidate_id"])
    return record


@router.get("/status/{candidate_id}")
def get_status(candidate_id: str):
    record = get_onboarding_record(candidate_id)
    if not record:
        return {"status": "not_started", "progress": 0, "completed_steps": [], "pending_steps": []}

    onboarding_status = record.get("onboarding_status", "pending")

    # these are the steps that update independently
    step_fields = ["access_list", "equipment_list", "training_plan", "initial_tasks"]
    completed = [f for f in step_fields if record.get(f)]
    pending   = [f for f in step_fields if not record.get(f)]

    # documents only complete when candidate actually submits
    if record.get("documents_submitted_by_candidate"):
        completed.append("documents_collected")
    else:
        pending.append("documents_collected")

    return {
        "status":              onboarding_status,
        "progress":            _calculate_progress(record),
        "completed_steps":     completed,
        "pending_steps":       pending,
        "documents_submitted": record.get("documents_submitted_by_candidate", False),
        "welcome_sent":        record.get("welcome_sent_at") is not None,
    }


# ── POST endpoints ────────────────────────────────────────────────────────────

class StartPayload(BaseModel):
    candidate_id: str
    full_name: str
    email: str
    job_role: str
    decision: str = "hired"


@router.post("/start")
def start_onboarding(payload: StartPayload):
    emp_dict = payload.dict()
    try:
        validate_hired_employee(emp_dict)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    record_id = create_onboarding_record(emp_dict)
    return {
        "record_id": record_id,
        "message": f"Onboarding record created for {payload.full_name}",
    }


class RunAgentPayload(BaseModel):
    candidate_id: str
    job_role: str


@router.post("/run-agent")
def run_onboarding_agent(payload: RunAgentPayload):
    employee = get_candidate_by_id(payload.candidate_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Candidate not found")

    thread = threading.Thread(
        target=_run_sequential_onboarding,
        args=(payload.candidate_id, employee, payload.job_role),
        daemon=True,
    )
    thread.start()

    return {
        "message": f"Onboarding started for {employee['full_name']}",
        "status": "processing"
    }


# ── auto detect — single definition, no duplicate ────────────────────────────

@router.post("/auto-detect-and-onboard")
def auto_detect_and_onboard():
    """
    Detects newly hired candidates with no onboarding record
    and starts their onboarding automatically using sequential tools.
    """
    from bson import ObjectId

    hired = get_hired_candidates()
    if not hired:
        return {"message": "No hired candidates found"}

    new_hires = []
    for candidate in hired:
        candidate_id = candidate["candidate_id"]
        existing = db["onboarding_records"].find_one({
            "candidate_id": ObjectId(candidate_id)
            if isinstance(candidate_id, str) else candidate_id
        })
        if not existing:
            new_hires.append(candidate)

    if not new_hires:
        return {"message": "All hired candidates already have onboarding records"}

    results = []
    for employee in new_hires:
        try:
            create_onboarding_record(employee)

            thread = threading.Thread(
                target=_run_sequential_onboarding,
                args=(
                    employee["candidate_id"],
                    employee,
                    employee["job_role"],
                ),
                daemon=True,
            )
            thread.start()
            results.append(f"✓ Started for {employee['full_name']}")

        except Exception as e:
            results.append(f"✗ Failed for {employee['full_name']}: {str(e)}")

    return {"detected": len(new_hires), "results": results}


# ── document submission ───────────────────────────────────────────────────────

class DocumentSubmission(BaseModel):
    candidate_id: str
    nda_signed: bool
    cnic_number: str 


@router.get("/submit-documents/{candidate_id}")
def get_document_form(candidate_id: str):
    employee = get_candidate_by_id(candidate_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Candidate not found")

    record = get_onboarding_record(candidate_id)
    if not record:
        raise HTTPException(status_code=404, detail="Onboarding record not found")

    if record.get("documents_submitted_by_candidate"):
        return {
            "already_submitted": True,
            "message": "You have already submitted your documents.",
        }

    return {
        "already_submitted": False,
        "candidate_id": candidate_id,
        "full_name": employee["full_name"],
        "job_role": employee["job_role"],
        "required_documents": [
            "NDA signature",
            "Government-issued ID proof",
            "Bank account details",
            "Emergency contact information",
        ],
    }


@router.post("/submit-documents")
def submit_documents(payload: DocumentSubmission):
    record = get_onboarding_record(payload.candidate_id)
    if not record:
        raise HTTPException(status_code=404, detail="Onboarding record not found")

    if record.get("onboarding_status") == "completed":
        return {"message": "Your onboarding is already complete. Welcome to the team!"}

    if not payload.nda_signed:
        raise HTTPException(status_code=400, detail="NDA must be signed.")

    submitted_documents = [
        f"NDA — signed",
        f"CNIC — {payload.cnic_number}",
    ]

    update_onboarding_record(
        payload.candidate_id,
        {
            "documents_collected":              submitted_documents,
            "documents_collected_at":           datetime.utcnow(),
            "documents_submitted_by_candidate": True,
            "cnic_number":                      payload.cnic_number,
            "nda_signed":                       payload.nda_signed,
            "onboarding_status":                "documents_received",
        }
    )

    employee = get_candidate_by_id(payload.candidate_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Candidate not found")

    updated_record = get_onboarding_record(payload.candidate_id)

    thread = threading.Thread(
        target=_run_phase2_sequential,
        args=(payload.candidate_id, employee),
        daemon=True,
    )
    thread.start()

    return {
        "message": (
            f"Thank you {employee['full_name']}! "
            f"Documents received. Welcome email being sent shortly."
        )
    }


# ── manual endpoints ──────────────────────────────────────────────────────────

class CompletePayload(BaseModel):
    candidate_id: str


@router.post("/complete")
def complete_onboarding(payload: CompletePayload):
    employee = get_candidate_by_id(payload.candidate_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Candidate not found")
    record = get_onboarding_record(payload.candidate_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    result = send_welcome_email(employee, record)
    update_onboarding_record(
        payload.candidate_id,
        {
            "onboarding_status": "completed",
            "welcome_sent_at":   datetime.utcnow(),
            "completed_at":      datetime.utcnow(),
        }
    )
    return {"message": result}


@router.post("/send-rejections-by-role")
def send_rejections_by_role(job_role: str):
    rejected = get_rejected_candidates(job_role)
    if not rejected:
        return {"message": f"No rejected candidates for role: {job_role}"}
    results = [send_rejection_email(c) for c in rejected]
    return {"results": results}