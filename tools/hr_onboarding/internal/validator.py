# tools/hr_onboarding/internal/employee_validator.py

def validate_hired_employee(employee: dict) -> None:
    """
    Validates a candidate dict fetched from interview_feedback
    joined with candidates + jobs before creating an onboarding record.
    Fields come from: candidates.full_name, candidates.email,
      jobs.job_role, interview_feedback.decision
    """
    required_fields = ["candidate_id", "full_name", "email", "job_role"]
    missing = [f for f in required_fields if not employee.get(f)]
    if missing:
        raise ValueError(
            f"Missing required fields: {missing}. Cannot proceed with onboarding."
        )

    if employee.get("decision") != "hired":
        raise ValueError(
            f"{employee.get('full_name')} has decision='{employee.get('decision')}'. "
            f"Only candidates with decision='hired' can be onboarded."
        )