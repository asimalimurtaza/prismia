# Getting started with Prismia Backend
- Clone the repo.
- install deps using `pip install` from requirements.txt file.
- update `.env` file using the `.env.example` as a template.
- make sure to have all `client_secret` files needed for the backend such as Gmail API etc.
- run `uvicorn main:app --reload --host 0.0.0.0 --port 8000` to get the backend server started.
- send a user query to `/agent/hr` api endpoint from postman or frontend to interact with agent.

# Available HR Tools as of Feb, 2026
- `add_candidate_agent`: "Add a new candidate to the database with the provided details."
- `list_candidates`: "Retrieve a list of all candidates in the database."
- `update_candidate`: "Update the details of an existing candidate in the database."
- `delete_candidate`: "Remove a candidate from the database using their unique email (for now)."
- `fetch_candidate_details`: "Fetch detailed information about a specific candidate using their email."
- `candidate_exists`: "Check if a candidate exists in the database using their email."
- `count_candidates`: "Get the total number of candidates in the database."
- `search_candidates_by_status`: "Search for candidates based on their application status (e.g., 'applied', 'interviewing', 'hired', 'rejected')."
- `resume_screening_workflow`: "Perform resume screening for a candidate by fetching their resume from Gmail, extracting content, and embedding it for analysis."
  - `fetch_resumes`: "Fetch resumes from Gmail based on specified criteria (e.g., sender, subject, date)."
  - `extract_resume_content`: "Extract relevant information from the fetched resumes, such as skills, experience, and education."
  - `embed_resumes`: "Embed the extracted resume content using a vector database for efficient retrieval and analysis."