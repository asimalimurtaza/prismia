from langchain_core.tools import tool
from tools.hr_chat.internal.db_utils import get_resume_metadata, get_resume_embeddings, save_update_score_to_db
from tools.hr_chat.internal.embeddings_utils import store_resume_embedding
from tools.hr_chat.internal.fetch_resumes_internal import fetch_resumes as fetch_resumes_internal
from tools.hr_chat.internal.llm_parser import convert_to_json_llm
from tools.hr_chat.internal.resume_parser import parse_resume
from tools.hr_chat.internal.resume_scoring_utils import rule_based_scoring, llm_based_scoring


#done
@tool
def fetch_resumes_from_source(role: str) -> str:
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
def parse_embed_resumes_content(): # parse PDF/DOCX/TXT to structured text
    """
    Extracts content from resumes by parsing PDF, DOCX, or TXT files into structured text.
    Args:
        None/Optional parameters can be added for file paths or formats in the future.
    Returns:
        str: Confirmation message after extracting content.
    """
    #parse resume file to text. you can enhance it to handle multiple formats and files in a directory
    resume_text = parse_resume("resumes/Resume__AsimAliMurtaza.pdf") #give path to resume file/files

    #convert unstructured resume text to structured JSON using LLM.
    json_data = convert_to_json_llm(resume_text)

    #using the structured JSON data, create and store resume embeddings for ranking later.
    result = store_resume_embedding(json_data)

    print(result)

@tool
def rank_score_resumes():
    """
    Ranks resumes based on a combination of rule-based scoring and LLM-based scoring.
    Args:
    None/Optional parameters can be added for specific candidate IDs or role descriptions in the future.
    Returns:
    str: Confirmation message after ranking resumes.
    """
    candidate = {"candidate_id":"14cas945sdd","resume_id": "asasasasa", "role_description": "ASE"} #fetch candidate details from db and get resume_id for the candidate
    resume_metadata = get_resume_metadata(candidate["resume_id"]) #fetch resume metadata from db for a candidate

    embeddings = get_resume_embeddings(candidate["resume_id"])

    rb_score = rule_based_scoring(resume_metadata, embeddings, candidate["role_description"])

    llm_score = llm_based_scoring(resume_metadata, embeddings, candidate["role_description"])

    result = save_update_score_to_db(candidate["candidate_id"], rb_score, llm_score);

    print("Ranked resumes...")
