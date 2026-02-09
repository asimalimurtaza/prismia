from langchain_core.tools import tool
from tools.hr_chat.internal.embeddings_utils import store_resume_embedding
from tools.hr_chat.internal.fetch_resumes_internal import fetch_resumes as fetch_resumes_internal
from tools.hr_chat.internal.llm_parser import convert_to_json_llm
from tools.hr_chat.internal.resume_parser import parse_resume

#done
@tool
def fetch_resumes(role: str) -> str:
    """Fetch resumes related to a job role and store them locally.
    Args:
        role (str): The job role to fetch resumes for.
    Returns:
        str: Confirmation message with the number of resumes fetched.
    """

    # For simplicity, we are using a basic query format.
    query = f"subject:{role} OR '{role}'"

    # This function will fetch resumes from Gmail based on the query, save them locally, and store metadata in the database.
    records = fetch_resumes_internal(query)

    return f"Fetched and stored {len(records)} resumes locally."

@tool
def extract_resume_content(): # parse PDF/DOCX/TXT to structured text
    """
    Extracts content from resumes by parsing PDF, DOCX, or TXT files into structured text.
    Args:        None/Optional parameters can be added for file paths or formats in the future.
    Returns:        str: Confirmation message after extracting content.
    """
    #parse resume file to text. you can enhance it to handle multiple formats and files in a directory
    resume_text = parse_resume("resumes/Resume__AsimAliMurtaza.pdf") #give path to resume file/files

    #convert unstructured resume text to structured JSON using LLM.
    json_data = convert_to_json_llm(resume_text)

    #using the structured JSON data, create and store resume embeddings for ranking later.
    result = store_resume_embedding(json_data)

    print(result)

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