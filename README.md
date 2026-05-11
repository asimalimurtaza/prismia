# Getting Started with Prismia Backend

## Setup Instructions

* Clone the repository.
* Install dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
```

* Configure environment variables using `.env.example` as a template.

* Ensure all required Google API credential files are available:

  * Gmail API `client_secret.json`
  * Google Calendar API credentials
  * Any additional OAuth credential files required by workflows

* Start the FastAPI backend server:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

* Interact with the HR Agent using:

```text
POST /agent/hr
```

You can send requests from:

* Frontend
* Postman
* cURL
* Any REST client

---

# Available HR Tools (Agent Chat Tools)

## Candidate Management Tools

### `add_candidate_agent`

Add a new candidate to the database.

### `fetch_candidate_details`

Fetch detailed information about a candidate using their name.

### `update_candidate`

Update candidate information using email.

### `delete_candidate`

Delete a candidate using email.

### `candidate_exists`

Check whether a candidate already exists.

### `list_candidates`

Retrieve paginated candidate records.

### `count_candidates`

Return total number of candidates.

### `search_candidates_by_source`

Search candidates by source such as:

* upload
* referral
* chat_agent

### `get_recent_candidates`

Fetch recently added candidates.

### `get_candidates_by_source`

Retrieve candidates grouped by source.

### `get_candidate_by_email`

Fetch candidate details using email.

---

# Resume & Resume Intelligence Tools

### `get_candidate_resume`

Fetch stored resume for a candidate.

### `get_resume_parsed_data`

Retrieve parsed resume data including:

* skills
* education
* experience

### `get_resume_text`

Fetch raw extracted resume text.

### `list_uploaded_resumes`

Retrieve uploaded resumes.

### `get_resume_by_file_name`

Fetch resume using uploaded file name.

### `search_candidates_by_skill`

Search resumes containing a specific skill.

### `get_top_skills_from_resumes`

Return most common skills extracted from resumes.

---

# Job Management Tools

### `list_active_jobs`

Retrieve all active job descriptions.

### `get_job_details`

Fetch complete job details.

### `search_jobs_by_skill`

Find jobs requiring a specific skill.

### `get_job_by_jd_id`

Retrieve job using JD ID.

### `get_jobs_by_experience`

Fetch jobs based on minimum experience requirement.

### `get_most_applied_jobs`

Return jobs with highest number of applications/screenings.

---

# Screening & Candidate Evaluation Tools

### `get_screening_details`

Fetch complete screening result details.

### `get_candidate_screening_history`

Retrieve screening history for a candidate.

### `get_top_candidates_for_job`

Return highest scoring candidates for a job.

### `get_shortlisted_candidates`

Retrieve shortlisted candidates for a job.

### `get_rejected_candidates`

Retrieve rejected candidates for a job.

### `get_screening_feedback`

Fetch LLM-generated screening feedback.

### `get_best_matching_candidate`

Return best matching candidate for a job.

### `get_failed_screenings`

Retrieve low-scoring or failed screening results.

---

# Interview Scheduling & Tracking Tools

### `get_upcoming_interviews`

Retrieve scheduled upcoming interviews.

### `update_interview_status`

Update interview status.

### `get_interview_details`

Fetch interview details.

### `get_candidate_interviews`

Retrieve all interviews for a candidate.

### `get_interviews_by_status`

Retrieve interviews filtered by status.

### `get_pending_email_interviews`

Fetch interviews whose emails are pending.

### `get_interviewer_schedule`

Retrieve interviews assigned to an interviewer.

### `get_todays_interviews`

Fetch interviews scheduled for today.

### `get_overdue_interviews`

Retrieve interviews whose scheduled time has passed but status is unchanged.

### `get_interviews_needing_email`

Fetch interviews where notification emails are not sent.

### `get_best_candidate_for_interview`

Return highest-ranked shortlisted candidate not yet interviewed.

# Tech Stack

* FastAPI
* MongoDB
* LangChain
* LangGraph
* Sentence Transformers
* Google Gmail API
* Google Calendar API
* Vector Embeddings
* AI Workflow Orchestration

---

# Notes

* MongoDB is used as the primary database.
* Resume and JD embeddings are stored for semantic similarity analysis.
* Google OAuth tokens must be generated before Gmail/Calendar integrations work.
* Ensure all required `.env` variables are configured correctly before starting the server.
