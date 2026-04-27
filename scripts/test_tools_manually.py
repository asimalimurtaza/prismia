import os
os.environ["USE_MOCK_EMPLOYEES"] = "true"  # flip to "false" to use real DB

from tools.hr_onboarding.onboarding_tools import (
    fetch_hired_employees,
    create_onboarding_record,
    assign_department_resources,
    send_welcome_email,
)

EMPLOYEE_ID = "00000000-0000-0000-0000-000000000001"

print("\n--- Step 1: Fetch ---")
print(fetch_hired_employees.invoke({}))

print("\n--- Step 2: Create record ---")
print(create_onboarding_record.invoke({"employee_id": EMPLOYEE_ID}))

print("\n--- Step 3: Assign resources ---")
print(assign_department_resources.invoke({"employee_id": EMPLOYEE_ID}))

print("\n--- Step 4: Send email ---")
print(send_welcome_email.invoke({"employee_id": EMPLOYEE_ID}))