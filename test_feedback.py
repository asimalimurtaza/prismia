import requests

BASE_URL = "http://localhost:8000"
SESSION_ID = "test-session-002"
FRESH_INTERVIEW_ID = "69fb800358e893173f37818e"

def chat(message: str) -> str:
    response = requests.post(
        f"{BASE_URL}/agent/hr/interview-scheduling",
        json={
            "session_id": SESSION_ID,
            "message": message
        }
    )
    result = response.json()["response"]
    print(f"\nUSER: {message}")
    print(f"AGENT: {result}")
    return result

# ─────────────────────────────────────
# Step 1: Fetch candidates
# ─────────────────────────────────────
print("\n=== STEP 1: Fetch Candidates ===")
chat("Fetch shortlisted candidates for Senior Python Developer")

# ─────────────────────────────────────
# Step 2: Schedule interviews
# ─────────────────────────────────────
print("\n=== STEP 2: Schedule Interviews ===")
chat("Schedule interviews for tomorrow 3pm for Senior Python Developer")

# ─────────────────────────────────────
# Step 3: Send emails
# ─────────────────────────────────────
print("\n=== STEP 3: Send Emails ===")
chat("Send interview invitation emails to all scheduled candidates")

# ─────────────────────────────────────
# Step 4: Suggest decision
# ─────────────────────────────────────
print("\n=== STEP 4: Suggest Decision ===")
chat(
    f"Suggest a hiring decision for interview id {FRESH_INTERVIEW_ID} "
    f"with technical score 6, communication score 5, cultural fit score 8, "
    f"strengths: Good communication and Python experience, "
    f"weaknesses: Weak technical fundamentals"
)

# ─────────────────────────────────────
# Step 5: Submit feedback
# ─────────────────────────────────────
print("\n=== STEP 5: Submit Feedback ===")
chat(
    f"Submit feedback for interview id {FRESH_INTERVIEW_ID} with "
    f"technical score 6, communication score 5, cultural fit score 8, "
    f"strengths: Good communication and Python experience, "
    f"weaknesses: Weak technical fundamentals, "
    f"decision: rejected, "
    f"reasoning: Candidate lacks required seniority in Python and FastAPI"
)

# ─────────────────────────────────────
# Step 6: Verify feedback saved
# ─────────────────────────────────────
print("\n=== STEP 6: Get Feedback ===")
chat(f"Get feedback for interview id {FRESH_INTERVIEW_ID}")

