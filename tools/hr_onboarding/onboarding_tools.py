import os
from dotenv import load_dotenv
from langchain_core.tools import tool
from datetime import datetime

load_dotenv()

USE_MOCK = os.getenv("USE_MOCK_EMPLOYEES", "true").lower() == "true"

# in-memory store for mock testing
MOCK_ONBOARDING_RECORDS = {}


def _get_employee(employee_id: str) -> dict | None:
    if USE_MOCK:
        from tools.hr_onboarding.internal.mock_employees import MOCK_EMPLOYEES
        return next((e for e in MOCK_EMPLOYEES if e["_id"] == employee_id), None)

    from models.hr.employee_model import get_employee_by_id
    return get_employee_by_id(employee_id)


@tool
def fetch_hired_employees() -> str:
    """
    Fetches all employees with status hired from the HR database.
    """
    from tools.hr_onboarding.internal.employee_fetcher import fetch_employees_by_status
    employees = fetch_employees_by_status(status="hired")

    if not employees:
        return "No employees with hired status found."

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
        return f"Employee {employee_id} not found."

    if emp.get("status") not in ("hired", "onboarding"):
        return f"Employee {emp['full_name']} is not in hired status."

    if USE_MOCK:
        if employee_id in MOCK_ONBOARDING_RECORDS:
            return f"Onboarding record already exists for {emp['full_name']}."
        MOCK_ONBOARDING_RECORDS[employee_id] = {
            "employee_id": employee_id,
            "full_name": emp["full_name"],
            "department": emp["department"],
            "onboarding_status": "pending",
            "created_at": str(datetime.utcnow()),
        }
        return f"[MOCK] Onboarding record created for {emp['full_name']}"

    # real pymongo
    from models.hr.onboarding_record_model import create_onboarding_record as _create
    record_id = _create(emp)
    return f"Onboarding record created for {emp['full_name']} (id: {record_id})"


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

    # real pymongo
    from models.hr.onboarding_record_model import update_onboarding_record
    update_onboarding_record(employee_id, {
        "equipment_list": resources["equipment"],
        "access_list": resources["access"],
        "onboarding_status": "in_progress",
    })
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

    from tools.hr_onboarding.internal.email_utils import send_welcome_email as _send
    result = _send(emp)

    if USE_MOCK:
        if employee_id in MOCK_ONBOARDING_RECORDS:
            MOCK_ONBOARDING_RECORDS[employee_id]["onboarding_status"] = "completed"
            MOCK_ONBOARDING_RECORDS[employee_id]["welcome_sent_at"] = str(datetime.utcnow())
        return f"[MOCK] {result}"

    # real pymongo
    from models.hr.onboarding_record_model import update_onboarding_record
    update_onboarding_record(employee_id, {
        "onboarding_status": "completed",
        "welcome_sent_at": datetime.utcnow(),
        "completed_at": datetime.utcnow(),
    })

    # update employee status in colleague's collection
    from databases.mongo_db import employees_col
    employees_col.update_one(
        {"_id": employee_id},
        {"$set": {"status": "active"}}
    )
    return result