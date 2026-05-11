from langchain_core.tools import tool
from datetime import datetime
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
    send_document_request_email,
    send_account_setup_email,
)


@tool
def fetch_hired_employees(job_role: str) -> list:
    """Fetch all candidates with decision=hired for a given job role."""
    results = get_hired_candidates(job_role)
    if not results:
        return f"No hired candidates found for job role: {job_role}"
    return results


@tool
def create_employee_onboarding_record(employee: dict) -> str:
    """
    Validate and create onboarding record for a hired candidate.
    Skips if record already exists.
    """
    try:
        validate_hired_employee(employee)
    except ValueError as e:
        return f"Validation failed: {str(e)}"
    record_id = create_onboarding_record(employee)
    return f"Onboarding record created for {employee['full_name']} → {record_id}"


@tool
def setup_accounts_and_access(candidate_id: str) -> str:
    """
    Set up all system accounts for the candidate.
    In production calls Google Workspace, Slack, GitHub APIs.
    In dev mode logs actions and updates DB.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if record.get("access_list") and len(record["access_list"]) > 0:
        return f"Access already configured: {record['access_list']}. Skipping."

    employee = get_candidate_by_id(candidate_id)
    if not employee:
        return f"ERROR: Candidate {candidate_id} not found"

    access_list = [
        "Google Workspace — account created",
        "Slack — invited to workspace",
        "GitHub — added to organization",
        "Jira — account provisioned",
    ]

    update_onboarding_record(
        candidate_id,
        {
            "access_list": access_list,
            "access_setup_at": datetime.utcnow(),
            "onboarding_status": "access_setup",
        }
    )

    send_account_setup_email(employee, access_list)

    updated = get_onboarding_record(candidate_id)
    if not updated.get("access_list"):
        return f"ERROR: Access list was not saved for {candidate_id}"

    return f"✓ Accounts set up for {employee['full_name']}: {access_list}"


@tool
def assign_equipment(candidate_id: str) -> str:
    """
    Assign equipment based on job role.
    HR physically prepares equipment based on this DB record.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if record.get("equipment_list") and len(record["equipment_list"]) > 0:
        return f"Equipment already assigned: {record['equipment_list']}. Skipping."

    employee = get_candidate_by_id(candidate_id)
    job_role = employee.get("job_role", "").lower() if employee else ""

    if "engineer" in job_role or "developer" in job_role:
        equipment_list = [
            "MacBook Pro 14 — to be prepared by IT",
            "External monitor — to be prepared by IT",
            "Access card — to be prepared by Admin",
            "Mechanical keyboard — to be prepared by IT",
        ]
    elif "hr_onboarding" in job_role or "coordinator" in job_role:
        equipment_list = [
            "MacBook Air — to be prepared by IT",
            "External monitor — to be prepared by IT",
            "Access card — to be prepared by Admin",
        ]
    else:
        equipment_list = [
            "Laptop — to be prepared by IT",
            "Access card — to be prepared by Admin",
            "Mouse — to be prepared by IT",
        ]

    update_onboarding_record(
        candidate_id,
        {
            "equipment_list": equipment_list,
            "equipment_assigned_at": datetime.utcnow(),
            "onboarding_status": "equipment_assigned",
        }
    )

    updated = get_onboarding_record(candidate_id)
    if not updated.get("equipment_list"):
        return f"ERROR: Equipment list was not saved for {candidate_id}"

    return f"✓ Equipment assigned for {employee['full_name']}: {equipment_list}"


@tool
def schedule_training_and_orientation(candidate_id: str) -> str:
    """
    Schedule training and orientation sessions.
    In production creates Google Calendar events.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if record.get("training_plan") and len(record["training_plan"]) > 0:
        return f"Training already scheduled: {record['training_plan']}. Skipping."

    training_plan = [
        "Day 1 — Company overview and culture session",
        "Day 1 — HR policies and benefits walkthrough",
        "Day 2 — Security and compliance training",
        "Day 2 — Tools and systems walkthrough",
        "Day 3 — Team introduction and buddy meeting",
        "Week 1 — Role-specific onboarding sessions",
    ]

    update_onboarding_record(
        candidate_id,
        {
            "training_plan": training_plan,
            "training_scheduled_at": datetime.utcnow(),
            "onboarding_status": "training_scheduled",
        }
    )

    updated = get_onboarding_record(candidate_id)
    if not updated.get("training_plan"):
        return f"ERROR: Training plan was not saved for {candidate_id}"

    return f"✓ Training scheduled: {training_plan}"


@tool
def assign_initial_tasks(candidate_id: str) -> str:
    """
    Assign first week tasks based on job role.
    In production creates Jira tickets.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if record.get("initial_tasks") and len(record["initial_tasks"]) > 0:
        return f"Tasks already assigned: {record['initial_tasks']}. Skipping."

    employee = get_candidate_by_id(candidate_id)
    job_role = employee.get("job_role", "").lower() if employee else ""

    if "engineer" in job_role or "developer" in job_role:
        tasks = [
            "Set up local development environment",
            "Read system architecture documentation",
            "Complete security training module",
            "Meet with team lead for project overview",
            "Submit all required HR documents",
            "Complete first code review with buddy",
        ]
    elif "hr_onboarding" in job_role:
        tasks = [
            "Shadow HR team for first two days",
            "Read HR policies and procedures document",
            "Complete compliance training",
            "Meet with HR manager for role overview",
            "Submit all required HR documents",
        ]
    else:
        tasks = [
            "Meet your team and manager",
            "Read company handbook",
            "Complete compliance training",
            "Submit all required HR documents",
            "Set up your workspace",
        ]

    update_onboarding_record(
        candidate_id,
        {
            "initial_tasks": tasks,
            "tasks_assigned_at": datetime.utcnow(),
            "onboarding_status": "tasks_assigned",
        }
    )

    updated = get_onboarding_record(candidate_id)
    if not updated.get("initial_tasks"):
        return f"ERROR: Initial tasks were not saved for {candidate_id}"

    return f"✓ Initial tasks assigned: {tasks}"


@tool
def request_documents_from_candidate(candidate_id: str) -> str:
    """
    Send email to candidate with link to Next.js document submission form.
    Sets status to awaiting_documents.
    Does NOT send welcome email — waits for candidate to submit form.
    Welcome email is triggered automatically when candidate submits.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if record.get("documents_submitted_by_candidate"):
        return "Documents already submitted by candidate. Skipping."

    if record.get("documents_collected") and len(record["documents_collected"]) > 0:
        return "Document request already sent. Waiting for candidate submission."

    employee = get_candidate_by_id(candidate_id)
    if not employee:
        return f"ERROR: Candidate {candidate_id} not found"

    result = send_document_request_email(employee, candidate_id)

    update_onboarding_record(
        candidate_id,
        {
            "documents_collected": [
                "Document request email sent — awaiting candidate submission"
            ],
            "documents_collected_at": datetime.utcnow(),
            "documents_submitted_by_candidate": False,
            "onboarding_status": "awaiting_documents",
        }
    )

    return (
        f"✓ Document request sent to {employee['email']}.\n"
        f"  Candidate will submit via the Next.js form.\n"
        f"  Welcome email will be sent automatically on submission.\n"
        f"  {result}"
    )


@tool
def track_onboarding_progress(candidate_id: str) -> dict:
    """
    Check current onboarding progress.
    Agent uses this to decide what steps are done and what is pending.
    Returns completed steps, pending steps, and whether all is complete.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return {"error": f"No onboarding record found for {candidate_id}"}

    steps = {
        "documents_collected": record.get("documents_collected", []),
        "access_list":         record.get("access_list", []),
        "equipment_list":      record.get("equipment_list", []),
        "training_plan":       record.get("training_plan", []),
        "initial_tasks":       record.get("initial_tasks", []),
    }

    completed = [k for k, v in steps.items() if v]
    pending   = [k for k, v in steps.items() if not v]

    return {
        "candidate_id":        candidate_id,
        "full_name":           record.get("full_name"),
        "status":              record.get("onboarding_status"),
        "documents_submitted": record.get("documents_submitted_by_candidate", False),
        "completed_steps":     completed,
        "pending_steps":       pending,
        "all_complete":        len(pending) == 0,
        "details":             steps,
    }


@tool
def complete_onboarding_and_send_email(candidate_id: str) -> str:
    """
    Phase 2 — called automatically when candidate submits documents.
    Verifies all steps done then sends welcome email.
    Only completes if documents_submitted_by_candidate = True.
    """
    record = get_onboarding_record(candidate_id)
    if not record:
        return f"ERROR: No onboarding record found for {candidate_id}"

    if not record.get("documents_submitted_by_candidate"):
        return (
            "Cannot complete — waiting for candidate to submit documents.\n"
            "Welcome email will be sent automatically once they submit."
        )

    pending = [
        field for field in [
            "access_list",
            "equipment_list",
            "training_plan",
            "initial_tasks",
        ]
        if not record.get(field)
    ]

    if pending:
        return f"ERROR: Cannot complete. These steps still pending: {pending}"

    employee = get_candidate_by_id(candidate_id)
    if not employee:
        return f"ERROR: Candidate {candidate_id} not found."

    result = send_welcome_email(employee, record)

    update_onboarding_record(
        candidate_id,
        {
            "onboarding_status": "completed",
            "welcome_sent_at":   datetime.utcnow(),
            "completed_at":      datetime.utcnow(),
        }
    )

    return (
        f"✓ Onboarding completed for {employee['full_name']}.\n"
        f"  All steps verified: accounts, equipment, training, tasks, documents.\n"
        f"  {result}"
    )


@tool
def send_rejection_emails(job_role: str) -> str:
    """
    Send rejection emails to ALL candidates with decision=rejected
    for the given job role. Runs immediately after hiring decision.
    """
    rejected = get_rejected_candidates(job_role)
    if not rejected:
        return f"No rejected candidates found for role: {job_role}"

    results = []
    for candidate in rejected:
        result = send_rejection_email(candidate)
        results.append(
            f"✓ {candidate['full_name']} ({candidate['email']}) — {result}"
        )

    return (
        f"Rejection emails sent to {len(rejected)} candidate(s) "
        f"for {job_role}:\n" + "\n".join(results)
    )