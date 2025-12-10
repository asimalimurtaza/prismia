from langchain_core.tools import tool


@tool
def post_job_on_indeed(job_title: str, location: str) -> str:
    """
    Mocks posting a job to Indeed.
    Args:
        job_title (str): The title of the job.
        location (str): The location for the job.
    Returns:
        str: A confirmation message.
    """
    print(f"Posting job '{job_title}' in '{location}' on Indeed.")
    return f"Successfully posted job '{job_title}' in '{location}'."


@tool
def shortlist_candidates(job_title: str) -> str:
    """
    Mocks shortlisting candidates for a given job.
    Args:
        job_title (str): The title of the job for which to shortlist candidates.
    Returns:
        str: A confirmation message.
    """
    print(f"Shortlisting candidates for '{job_title}'.")
    return f"Candidates for '{job_title}' have been shortlisted."


@tool
def schedule_interview(candidate_name: str) -> str:
    """
    Mocks scheduling an interview with a specific candidate.
    Args:
        candidate_name (str): The name of the candidate to schedule an interview with.
    Returns:
        str: A confirmation message.
    """
    print(f"Scheduling interview for '{candidate_name}'.")
    return f"Interview scheduled for '{candidate_name}'."


@tool
def post_job_on_linkedin(job_title: str, location: str) -> str:
    """
    Mocks posting a job to LinkedIn.
    Args:
        job_title (str): The title of the job.
        location (str): The location for the job.
    Returns:
        str: A confirmation message.
    """
    print(f"Posting job '{job_title}' in '{location}' on LinkedIn.")
    return f"Successfully posted job '{job_title}' in '{location}' on LinkedIn."


@tool
def screen_resumes(job_title: str) -> str:
    """
    Mocks screening resumes for a given job title.
    Args:
        job_title (str): The job title to match resumes against.
    Returns:
        str: A confirmation message.
    """
    print(f"Screening resumes for '{job_title}'.")
    return f"Resumes have been screened and matched for '{job_title}'."


@tool
def draft_offer_letter(candidate_name: str, job_title: str) -> str:
    """
    Mocks drafting an offer letter for a candidate.
    Args:
        candidate_name (str): The candidate's name.
        job_title (str): The job title being offered.
    Returns:
        str: A confirmation message.
    """
    print(f"Drafting offer letter for '{candidate_name}' for '{job_title}'.")
    return f"Offer letter drafted for '{candidate_name}' for '{job_title}'."


@tool
def send_assessment(candidate_name: str, assessment_type: str) -> str:
    """
    Mocks sending a pre-employment assessment to a candidate.
    Args:
        candidate_name (str): The name of the candidate.
        assessment_type (str): The type of assessment (e.g., coding test, aptitude test).
    Returns:
        str: A confirmation message.
    """
    print(f"Sending {assessment_type} assessment to '{candidate_name}'.")
    return f"{assessment_type} assessment sent to '{candidate_name}'."


@tool
def conduct_background_check(candidate_name: str) -> str:
    """
    Mocks conducting a background check on a candidate.
    Args:
        candidate_name (str): The name of the candidate.
    Returns:
        str: A confirmation message.
    """
    print(f"Conducting background check for '{candidate_name}'.")
    return f"Background check completed for '{candidate_name}'."


@tool
def generate_interview_questions(job_title: str) -> str:
    """
    Mocks generating interview questions for a specific job title.
    Args:
        job_title (str): The job title for which to generate questions.
    Returns:
        str: A list of generated interview questions.   
    print(f"Generating interview questions for '{job_title}'.")
    return f"Generated interview questions for '{job_title}'."
    """
    print(f"Generating interview questions for '{job_title}'.")
    return f"Generated interview questions for '{job_title}'."


@tool
def send_rejection_email(candidate_name: str) -> str:
    """
    Mocks sending a rejection email to a candidate.
    Args:
        candidate_name (str): The name of the candidate.
    Returns:
        str: A confirmation message.
    """
    print(f"Sending rejection email to '{candidate_name}'.")
    return f"Rejection email sent to '{candidate_name}'."


@tool
def onboard_new_hire(candidate_name: str, start_date: str) -> str:
    """
    Mocks onboarding a new hire.
    Args:
        candidate_name (str): The name of the new hire.
        start_date (str): The start date for the new hire.
    Returns:
        str: A confirmation message.
    """
    print(
        f"Onboarding new hire '{candidate_name}' starting on '{start_date}'.")
    return f"New hire '{candidate_name}' onboarded starting on '{start_date}'."


@tool
def update_job_posting(job_id: str, new_details: str) -> str:
    """
    Mocks updating a job posting with new details.
    Args:
        job_id (str): The ID of the job posting to update.
        new_details (str): The new details to update the job posting with.
    Returns:
        str: A confirmation message.
    """
    print(f"Updating job posting '{job_id}' with new details.")
    return f"Job posting '{job_id}' updated with new details."
