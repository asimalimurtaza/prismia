import os
from dotenv import load_dotenv

load_dotenv()

USE_MOCK = os.getenv("USE_MOCK_EMPLOYEES", "true").lower() == "true"

def fetch_employees_by_status(status: str = "hired") -> list:
    if USE_MOCK:
        from tools.hr_onboarding.internal.mock_employees import MOCK_EMPLOYEES
        return [e for e in MOCK_EMPLOYEES if e["status"] == status]

    # real pymongo query
    from models.hr.employee_model import get_employees_by_status
    return get_employees_by_status(status)