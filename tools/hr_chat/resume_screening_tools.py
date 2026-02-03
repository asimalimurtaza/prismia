from langchain_core.tools import tool
from tools.hr_chat.internal.fetch_resumes_internal import fetch_resumes as fetch_resumes_internal
from databases.postgres import get_db


@tool
def fetch_resumes(role: str) -> str:
    """Fetch resumes related to a job role and store them locally.
    Args:
        role (str): The job role to fetch resumes for.
    Returns:
        str: Confirmation message with the number of resumes fetched.
    """
    query = f"subject:{role} OR '{role}'"
    records = fetch_resumes_internal(query)
    return f"Fetched and stored {len(records)} resumes locally."
@tool
def extract_resume_content(): # parse PDF/DOCX/TXT to structured text
    """
    Mocks extracting content from resumes in various formats.
    """
    print("Extracting resume content...")
@tool
def rank_resumes(): # score resumes based on skills/projects/experience
    """
    Mocks ranking resumes based on skills, projects, and experience.
    """
    print("Ranking resumes...")
@tool
def store_ranked_resumes(): #store ranking & structured data in DB
    """
    Mocks storing ranked resumes into the database.
    """
    print("Storing ranked resumes...")