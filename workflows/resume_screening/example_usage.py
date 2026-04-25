"""
example_usage.py

Quick-start examples for the Resume Screening module.
Run this file after setting up your .env and MongoDB.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import logging
from dotenv import load_dotenv
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

# ─────────────────────────────────────────────
# 1. Seed a sample job into MongoDB
# ─────────────────────────────────────────────

def seed_sample_job() -> str:
    """Insert a sample job and return its ID."""
    client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = client[os.getenv("MONGO_DB_NAME", "prismia")]

    job = {
        "title": "Senior Python Developer",
        "description": (
            "We are looking for a Senior Python Developer with strong backend experience. "
            "The ideal candidate will have expertise in Python, FastAPI, and MongoDB. "
            "Experience with LangChain, machine learning, and cloud platforms (AWS/GCP) is a plus. "
            "The role involves building scalable APIs, designing data pipelines, and collaborating "
            "with cross-functional teams to deliver AI-powered products."
        ),
        "required_skills": [
            "Python", "FastAPI", "MongoDB", "REST APIs",
            "Docker", "Git", "SQL"
        ],
        "min_experience_years": 4.0,
        "education_requirement": "Bachelor",
        "jd_embedding": None,
        "created_at": datetime.utcnow(),
        "is_active": True,
    }

    result = db.jobs.insert_one(job)
    job_id = str(result.inserted_id)
    print(f"✅ Job seeded with ID: {job_id}")
    return job_id


# ─────────────────────────────────────────────
# 2. Run screening from file upload
# ─────────────────────────────────────────────

def run_from_file(resume_path: str, job_id: str):
    """Screen a resume from a local file path."""
    #from resume_screening.workflows.workflow import run_resume_screening
    from workflows.resume_screening.workflow import run_resume_screening

    print(f"\n🚀 Screening resume: {resume_path}")
    print(f"   Against job ID: {job_id}\n")

    result = run_resume_screening(
        source="upload",
        job_id=job_id,
        file_path=resume_path,
        sender_email="candidate@example.com",  # optional override
    )

    _print_result(result)
    return result


# ─────────────────────────────────────────────
# 3. Run screening from Gmail
# ─────────────────────────────────────────────

def run_from_gmail(job_id: str):
    """Screen the latest unread Gmail resume for a job."""
    #from resume_screening.workflows.workflow import run_resume_screening
    from workflows.resume_screening.workflow import run_resume_screening

    print(f"\n📧 Fetching resume from Gmail...")
    result = run_resume_screening(source="gmail", job_id=job_id)
    _print_result(result)
    return result


# ─────────────────────────────────────────────
# 4. Run screening from Google Forms
# ─────────────────────────────────────────────

def run_from_forms(job_id: str):
    """Screen the latest unprocessed Google Forms submission."""
    #from resume_screening.workflows.workflow import run_resume_screening
    from workflows.resume_screening.workflow import run_resume_screening

    print(f"\n📋 Fetching resume from Google Forms...")
    result = run_resume_screening(source="forms", job_id=job_id)
    _print_result(result)
    return result


# ─────────────────────────────────────────────
# Output Printer
# ─────────────────────────────────────────────

def _print_result(result: dict):
    print("=" * 60)
    if result.get("error"):
        print(f"❌ WORKFLOW ERROR: {result['error']}")
    else:
        status_icon = "✅" if result.get("status") == "shortlisted" else "❌"
        print(f"{status_icon} STATUS:          {result.get('status', 'N/A').upper()}")
        print(f"   Final Score:      {result.get('final_score')} / 100")
        print(f"   Skill Score:      {result.get('skill_score')}")
        print(f"   Experience Score: {result.get('experience_score')}")
        print(f"   Education Score:  {result.get('education_score')}")
        print(f"   Semantic Score:   {result.get('semantic_similarity_score')}")
        print(f"\n   Candidate ID:    {result.get('candidate_id')}")
        print(f"   Resume ID:       {result.get('resume_id')}")
        print(f"   Screening ID:    {result.get('screening_id')}")
        print(f"\n💬 LLM Feedback:\n{result.get('llm_feedback', 'N/A')}")
        breakdown = result.get("evaluation_breakdown", {})
        if breakdown:
            print(f"\n📊 Breakdown:")
            print(f"   Matched Skills: {breakdown.get('matched_skills', [])}")
            print(f"   Missing Skills: {breakdown.get('missing_skills', [])}")
            print(f"   Experience Gap: {breakdown.get('experience_gap', 0)} years")
            print(f"   Education Match: {breakdown.get('education_match')}")

    print("\n📝 Node Execution Log:")
    for log_entry in result.get("node_logs", []):
        print(f"   {log_entry}")
    print("=" * 60)


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Step 1: Seed a job (run once)
    job_id = seed_sample_job()

    # Step 2: Screen a local resume
    # Replace with your actual resume file path:
    run_from_file("sample_resume.pdf", job_id)

    # To screen from Gmail:
    # run_from_gmail(job_id)

    # To screen from Forms:
    # run_from_forms(job_id)