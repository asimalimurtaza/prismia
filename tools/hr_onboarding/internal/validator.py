def validate_employee_for_onboarding(employee: dict) -> None:
    required = ["id", "full_name", "email", "department", "start_date"]
    for field in required:
        if not employee.get(field):
            raise ValueError(f"Missing required employee field: {field}")
    if employee.get("status") not in ("hired", "onboarding"):
        raise ValueError(
            f"Employee {employee['full_name']} is not in 'hired' status. "
            f"Current status: {employee.get('status')}"
        )