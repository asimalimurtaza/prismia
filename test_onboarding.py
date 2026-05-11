# test_onboarding.py

from dotenv import load_dotenv
load_dotenv()

from models.hr_onboarding.employee_model import get_hired_candidates, get_rejected_candidates, get_candidate_by_id
from models.hr_onboarding.onboarding_record_model import create_onboarding_record, get_onboarding_record, update_onboarding_record
from tools.hr_onboarding.internal.validator import validate_hired_employee
from tools.hr_onboarding.internal.email_utils import send_welcome_email, send_rejection_email
from datetime import datetime

print("\n========== TEST 1: fetch hired candidates ==========")
hired = get_hired_candidates()
print(f"Found {len(hired)} hired candidates")
for e in hired:
    print(f"  → {e['full_name']} | {e['email']} | {e['job_role']}")

print("\n========== TEST 2: fetch rejected candidates ==========")
rejected = get_rejected_candidates()
print(f"Found {len(rejected)} rejected candidates")
for e in rejected:
    print(f"  → {e['full_name']} | {e['email']} | {e['job_role']}")

if not hired:
    print("\n❌ No hired candidates found — check your teammate's DB connection")
    exit()

employee = hired[0]

print("\n========== TEST 3: validate employee ==========")
try:
    validate_hired_employee(employee)
    print(f"✅ Validation passed for {employee['full_name']}")
except ValueError as e:
    print(f"❌ Validation failed: {e}")
    exit()

print("\n========== TEST 4: create onboarding record ==========")
record_id = create_onboarding_record(employee)
print(f"✅ Onboarding record created/found → {record_id}")

print("\n========== TEST 5: fetch onboarding record ==========")
record = get_onboarding_record(employee["candidate_id"])
print(f"✅ Record fetched → status: {record['onboarding_status']}")

print("\n========== TEST 6: update onboarding record ==========")
update_onboarding_record(employee["candidate_id"], {
    "documents_collected": ["NDA", "ID proof"],
    "documents_collected_at": datetime.utcnow(),
    "onboarding_status": "documents_collected",
})
updated = get_onboarding_record(employee["candidate_id"])
print(f"✅ Status updated → {updated['onboarding_status']}")
print(f"✅ Documents → {updated['documents_collected']}")

print("\n========== TEST 7: welcome email (dev mode) ==========")
result = send_welcome_email(employee, record)
print(f"✅ {result}")

print("\n========== TEST 8: rejection email (dev mode) ==========")
if rejected:
    result = send_rejection_email(rejected[0])
    print(f"✅ {result}")
else:
    print("⚠️  No rejected candidates to test with")

print("\n========== ALL TESTS DONE ==========")



# from dotenv import load_dotenv
# load_dotenv()

# from databases.mongo_db import db

# print("\n========== STEP 1: list all collections ==========")
# collections = db.list_collection_names()
# print(f"Collections found: {collections}")

# print("\n========== STEP 2: check interview_feedback ==========")
# feedback_count = db["interview_feedback"].count_documents({})
# print(f"Total documents in interview_feedback: {feedback_count}")

# if feedback_count > 0:
#     sample = db["interview_feedback"].find_one()
#     print(f"Sample document keys: {list(sample.keys())}")
#     print(f"Sample document: {sample}")

# print("\n========== STEP 3: check decision field values ==========")
# decisions = db["interview_feedback"].distinct("decision")
# print(f"Distinct 'decision' values found: {decisions}")

# print("\n========== STEP 4: check candidates collection ==========")
# candidates_count = db["candidates"].count_documents({})
# print(f"Total documents in candidates: {candidates_count}")

# if candidates_count > 0:
#     sample = db["candidates"].find_one()
#     print(f"Sample candidate keys: {list(sample.keys())}")
#     print(f"Sample candidate: {sample}")

# print("\n========== STEP 5: check interviews collection ==========")
# interviews_count = db["interviews"].count_documents({})
# print(f"Total documents in interviews: {interviews_count}")

# if interviews_count > 0:
#     sample = db["interviews"].find_one()
#     print(f"Sample interview keys: {list(sample.keys())}")
#     print(f"Sample interview: {sample}")

# print("\n========== STEP 6: check jobs collection ==========")
# jobs_count = db["jobs"].count_documents({})
# print(f"Total documents in jobs: {jobs_count}")

# if jobs_count > 0:
#     sample = db["jobs"].find_one()
#     print(f"Sample job keys: {list(sample.keys())}")
#     print(f"Sample job: {sample}")

# print("\n========== STEP 7: raw interview_feedback documents ==========")
# all_feedback = list(db["interview_feedback"].find())
# for doc in all_feedback:
#     print(f"  → {doc}")