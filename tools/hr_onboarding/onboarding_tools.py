import os
from langchain_core.tools import tool
from datetime import datetime

USE_MOCK = os.getenv("USE_MOCK_EMPLOYEES", "false").lower() == "true"

# in-memory store for mock onboarding records (replaces DB during testing)
MOCK_ONBOARDING_RECORDS = {}

def _get_employee(employee_id: str) -> dict | None:
    """Single place to fetch employee — mock or real DB."""
    if USE_MOCK:
        from tools.hr_onboarding.internal.mock_employees import MOCK_EMPLOYEES
        return next((e for e in MOCK_EMPLOYEES if e["_id"] == employee_id), None)
    
    # real DB — only runs when USE_MOCK=false
    from models.hr.employee_model import Employee
    emp = Employee.objects(id=employee_id).first()
    if not emp:
        return None
    return {
        "_id": str(emp.id),
        "full_name": emp.full_name,
        "email": emp.email,
        "job_title": emp.job_title,
        "department": emp.department,
        "start_date": str(emp.start_date),
        "status": emp.status,
    }


@tool
def fetch_hired_employees() -> str:
    """
    Fetches all employees with status 'hired' from the HR database.
    """
    from tools.hr_onboarding.internal.employee_fetcher import fetch_employees_by_status
    employees = fetch_employees_by_status(status="hired")
    if not employees:
        return "No employees with 'hired' status found."
    summary = "\n".join(
        f"- {e['full_name']} | {e['job_title']} | {e['department']} | starts {e['start_date']}"
        for e in employees
    )
    return f"Found {len(employees)} employee(s) ready for onboarding:\n{summary}"


@tool
def create_onboarding_record(employee_id: str) -> str:
    """
    Creates an onboarding record for a hired employee.
    """
    emp = _get_employee(employee_id)
    if not emp:
        return f"Employee with id {employee_id} not found."

    if emp["status"] not in ("hired", "onboarding"):
        return f"Employee {emp['full_name']} is not in hired status."

    if USE_MOCK:
        if employee_id in MOCK_ONBOARDING_RECORDS:
            return f"Onboarding record already exists for {emp['full_name']}."
        MOCK_ONBOARDING_RECORDS[employee_id] = {
            "employee_id": employee_id,
            "full_name": emp["full_name"],
            "department": emp["department"],
            "onboarding_status": "pending",
            "equipment_list": [],
            "access_list": [],
            "created_at": str(datetime.utcnow()),
        }
        return f"[MOCK] Onboarding record created for {emp['full_name']}"

    # real DB
    from databases.mongo_db import connect_db
    from models.hr.onboarding_record_model import OnboardingRecord
    from models.hr.employee_model import Employee
    connect_db()
    emp_obj = Employee.objects(id=employee_id).first()
    record = OnboardingRecord(
        employee=emp_obj,
        onboarding_status="pending",
        created_at=datetime.utcnow(),
    )
    record.save()
    return f"Onboarding record created for {emp['full_name']} (id: {record.id})"


@tool
def assign_department_resources(employee_id: str) -> str:
    """
    Assigns equipment and system access based on employee department.
    """
    emp = _get_employee(employee_id)
    if not emp:
        return f"Employee {employee_id} not found."

    from tools.hr_onboarding.internal.department_utils import get_resources_for_department
    resources = get_resources_for_department(emp["department"])

    if USE_MOCK:
        if employee_id in MOCK_ONBOARDING_RECORDS:
            MOCK_ONBOARDING_RECORDS[employee_id]["equipment_list"] = resources["equipment"]
            MOCK_ONBOARDING_RECORDS[employee_id]["access_list"] = resources["access"]
            MOCK_ONBOARDING_RECORDS[employee_id]["onboarding_status"] = "in_progress"
        return (
            f"[MOCK] Resources assigned for {emp['full_name']} ({emp['department']}):\n"
            f"  Equipment : {', '.join(resources['equipment'])}\n"
            f"  Access    : {', '.join(resources['access'])}"
        )

    # real DB
    from databases.mongo_db import connect_db
    from models.hr.onboarding_record_model import OnboardingRecord
    from models.hr.employee_model import Employee
    connect_db()
    emp_obj = Employee.objects(id=employee_id).first()
    OnboardingRecord.objects(employee=emp_obj).update(
        equipment_list=resources["equipment"],
        access_list=resources["access"],
        onboarding_status="in_progress",
    )
    return (
        f"Resources assigned for {emp['full_name']} ({emp['department']}):\n"
        f"  Equipment : {', '.join(resources['equipment'])}\n"
        f"  Access    : {', '.join(resources['access'])}"
    )


@tool
def send_welcome_email(employee_id: str) -> str:
    """
    Sends a welcome email and marks onboarding as complete.
    """
    emp = _get_employee(employee_id)
    if not emp:
        return f"Employee {employee_id} not found."

    from tools.hr_onboarding.internal.email_utils import send_welcome_email as _send_email
    result = _send_email(emp)

    if USE_MOCK:
        if employee_id in MOCK_ONBOARDING_RECORDS:
            MOCK_ONBOARDING_RECORDS[employee_id]["onboarding_status"] = "completed"
            MOCK_ONBOARDING_RECORDS[employee_id]["welcome_sent_at"] = str(datetime.utcnow())
        return f"[MOCK] {result}"

    # real DB
    from databases.mongo_db import connect_db
    from models.hr.onboarding_record_model import OnboardingRecord
    from models.hr.employee_model import Employee
    connect_db()
    emp_obj = Employee.objects(id=employee_id).first()
    OnboardingRecord.objects(employee=emp_obj).update(
        onboarding_status="completed",
        welcome_sent_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
    )
    emp_obj.update(status="active")
    return result