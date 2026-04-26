import os
from tools.hr_onboarding.internal.mock_employees import MOCK_EMPLOYEES  # ← single source

USE_MOCK = os.getenv("USE_MOCK_EMPLOYEES", "false").lower() == "true"

def fetch_employees_by_status(status: str = "hired") -> list:
    if USE_MOCK:
        return [e for e in MOCK_EMPLOYEES if e["status"] == status]

    # real DB query when colleague's data is ready
    from mongoengine.queryset.visitor import Q # type: ignore
    from models.hr.employee_model import Employee
    try:
        employees = Employee.objects(Q(status=status))
        return [
            {
                "_id": str(emp.id),
                "full_name": emp.full_name,
                "email": emp.email,
                "job_title": emp.job_title,
                "department": emp.department,
                "start_date": str(emp.start_date),
                "status": emp.status,
            }
            for emp in employees
        ]
    except Exception as e:
        raise RuntimeError(
            f"Could not fetch employees. "
            f"Colleague's DB may not be connected yet. Details: {e}"
        )