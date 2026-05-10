import requests

BASE_URL = "http://localhost:8000"
SESSION_ID = "test-session-003"
FRESH_INTERVIEW_ID = "69fd8033e57933ae8b1f3c03"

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
# Step 4: Suggest decision = ON HOLD
# ─────────────────────────────────────
print("\n=== STEP 4: Suggest Decision (ON HOLD) ===")
chat(
    f"Suggest a hiring decision for interview id {FRESH_INTERVIEW_ID} "
    f"with technical score 6, communication score 7, cultural fit score 7, "
    f"strengths: Good teamwork and decent communication, "
    f"weaknesses: Limited FastAPI experience and weak system design knowledge"
)


# ─────────────────────────────────────
# Step 5: Submit feedback = ON HOLD
# ─────────────────────────────────────
print("\n=== STEP 5: Submit Feedback (ON HOLD) ===")
chat(
    f"Submit feedback for interview id {FRESH_INTERVIEW_ID} with "
    f"technical score 6, communication score 7, cultural fit score 7, "
    f"strengths: Good teamwork and decent communication, "
    f"weaknesses: Limited FastAPI experience and weak system design knowledge, "
    f"decision: onhold, "
    f"reasoning: Candidate shows potential but requires stronger backend architecture "
    f"and FastAPI expertise before final hiring consideration"
)


# ─────────────────────────────────────
# Step 6: Verify feedback saved
# ─────────────────────────────────────
print("\n=== STEP 6: Get Feedback ===")
chat(f"Get feedback for interview id {FRESH_INTERVIEW_ID}")