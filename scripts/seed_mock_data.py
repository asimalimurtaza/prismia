import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from databases.postgres import SessionLocal
from models.hr_agent_models import (
    User, Candidate, Job, Application, ResumeScreening
)
from datetime import datetime
from decimal import Decimal

def seed():
    db = SessionLocal()

    # USERS (Interviewers / HR)
    hr = User(
        name="HR Manager",
        email="hr_onboarding@test.com",
        role="hr_onboarding"
    )

    interviewer = User(
        name="Tech Lead",
        email="techlead@test.com",
        role="interviewer"
    )

    db.add_all([hr, interviewer])
    db.commit()

    # JOBS
    backend_job = Job(
        title="Backend Developer",
        department="Engineering",
        description="API development using FastAPI & PostgreSQL"
    )

    frontend_job = Job(
        title="Frontend Developer",
        department="Engineering",
        description="React + UI development"
    )

    db.add_all([backend_job, frontend_job])
    db.commit()

    # CANDIDATES
    candidates = [
        Candidate(first_name="Ali", last_name="Raza", email="ali@test.com", phone="03001234567"),
        Candidate(first_name="Sara", last_name="Khan", email="sara@test.com", phone="03011234567"),
        Candidate(first_name="Ahmed", last_name="Hassan", email="ahmed@test.com", phone="03021234567"),
        Candidate(first_name="Ayesha", last_name="Noor", email="ayesha@test.com", phone="03031234567"),
    ]

    db.add_all(candidates)
    db.commit()

    # APPLICATIONS (screened)
    apps = [
        Application(candidate_id=candidates[0].id, job_id=backend_job.id, status="screened"),
        Application(candidate_id=candidates[1].id, job_id=backend_job.id, status="screened"),
        Application(candidate_id=candidates[2].id, job_id=backend_job.id, status="screened"),
        Application(candidate_id=candidates[3].id, job_id=frontend_job.id, status="screened"),
    ]

    db.add_all(apps)
    db.commit()

    # RESUME SCREENINGS (Scores)
    screenings = [
        ResumeScreening(
            candidate_id=candidates[0].id,
            experience_years=Decimal("2.5"),
            skill_match_score=Decimal("82.5"),
            role_fit_score=Decimal("78.2"),
            education_level="BS CS",
            email_similarity=Decimal("90.0"),
            resume_text="Backend dev with FastAPI experience"
        ),
        ResumeScreening(
            candidate_id=candidates[1].id,
            experience_years=Decimal("4.0"),
            skill_match_score=Decimal("91.2"),
            role_fit_score=Decimal("88.5"),
            education_level="MS CS",
            email_similarity=Decimal("95.0"),
            resume_text="Strong backend & system design"
        ),
        ResumeScreening(
            candidate_id=candidates[2].id,
            experience_years=Decimal("1.5"),
            skill_match_score=Decimal("70.0"),
            role_fit_score=Decimal("65.5"),
            education_level="BS SE",
            email_similarity=Decimal("88.0"),
            resume_text="Junior backend dev"
        ),
        ResumeScreening(
            candidate_id=candidates[3].id,
            experience_years=Decimal("3.0"),
            skill_match_score=Decimal("89.0"),
            role_fit_score=Decimal("85.0"),
            education_level="BS IT",
            email_similarity=Decimal("92.0"),
            resume_text="Frontend React dev"
        ),
    ]

    db.add_all(screenings)
    db.commit()

    db.close()
    print("✅ Mock HR data seeded successfully.")

if __name__ == "__main__":
    seed()
