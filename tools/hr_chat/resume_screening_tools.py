from langchain_core.tools import tool
from pymongo.network_layer import receive_data

from tools.hr_chat.internal.resume_db_utils import get_resume_metadata, get_resume_embeddings, save_update_score_to_db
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
        str: Confirmation message after fetching and storing resumes.
    """

    # For simplicity, we are using a basic query format.
    query = f"subject:{role} OR '{role}'"

    # This function will fetch resumes from Gmail based on the query, save them locally, and store metadata in the database.
    records = fetch_resumes_internal(query)

    return "Fetched and stored resumes for role: " + role + ". Total records: " + str(len(records))

@tool
def parse_embed_resumes_content(): # parse PDF/DOCX/TXT to structured text
    """
    Extracts content from resumes by parsing PDF, DOCX, or TXT files into structured text.
    Args:
        None/Optional parameters can be added for specific resume identifiers in the future.
    Returns:
        str: Confirmation message after extracting content.
    """
    email = "masimalimurtaza@gmail.com"
    record = get_resume_metadata(email) #get the resume metadata record using email or other identifier
    #parse resume file to text. you can enhance it to handle multiple formats and files in a directory
    resume_text = parse_resume(record["storage_path"]) #give path to resume file/files

    #convert unstructured resume text to structured JSON using LLM.
    json_data = convert_to_json_llm(resume_text)

    #using the structured JSON data, create and store resume embeddings for ranking later.
    result = store_resume_embedding(json_data, record["received_from"]) #you can modify this to use other identifiers as needed

    print(result)

@tool
def rank_score_resumes():
    """
    Ranks and scores resumes based on their relevance to a given job role description using both rule-based and LLM-based approaches.
    Args:        None/Optional parameters can be added for role description or candidate information in the future.
    Returns:
        str: Confirmation message after ranking and scoring resumes.
    """
    candidate = {
        "candidate_id": "6989b25837f58e3348698fe9",
        "resume_id": "6989b25837f58e3348698fe8",
        "role_description": "Software Engineer with experience in Python, Java, and cloud technologies. Must have strong problem-solving skills and experience with distributed systems."
    }

    # metadata = get_resume_metadata(candidate["resume_id"])
    metadata = {
        "file_name": "Resume__AsimAliMurtaza.pdf",
        "text": "Asim Ali Murtaza\nSoftware Engineer\n\nSummary:\nExperienced Software Engineer with a strong background in Python, Java, and cloud technologies. Proven track record of developing scalable applications and working with distributed systems.\n\nSkills:\n- Programming Languages: Python, Java\n- Cloud Platforms: AWS, Azure\n- Tools: Docker, Kubernetes\n- Databases: MySQL, MongoDB\n\nExperience:\nSoftware Engineer at Techlogix Company (2020 - Present)\n- Developed and maintained cloud-based applications using AWS and Azure.\n- Implemented microservices architecture using Docker and Kubernetes.\n- Collaborated with cross-functional teams to design scalable solutions.\n\nEducation:\nBachelor of Science in Computer Science, University of Example (2016 - 2020)"}
    embedding = get_resume_embeddings(candidate["resume_id"])

    rb = rule_based_scoring(metadata, embedding, candidate["role_description"])
    llm = llm_based_scoring(metadata, embedding, candidate["role_description"])

    result = save_update_score_to_db(candidate["candidate_id"], rb, llm)

    print("Ranked resumes...")
    return result
