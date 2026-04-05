from langchain_core.tools import tool
from utils.cosine_similarity import cosine_similarity
from tools.hr_chat.internal.resume_screening.resume_database_utils import get_resume_metadata, save_update_score_to_db, get_candidate_emails_par, get_candidate_emails_rec
from tools.hr_chat.internal.resume_screening.resume_embeddings_utils import store_resume_embedding, embed_text
from tools.hr_chat.internal.resume_screening.driver_fetch_resumes import fetch_resumes as fetch_resumes_internal
from tools.hr_chat.internal.resume_screening.resume_parser_utils import parser_resume_re, parser_resume_llm
from tools.hr_chat.internal.resume_screening.resume_scoring_utils import rule_based_scoring, llm_based_scoring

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
    print("Fetching resumes with query:", query)

    # This function will fetch resumes from Gmail based on the query, save them locally, and store metadata in the database.
    records = fetch_resumes_internal(query)

    return "Fetched and stored resumes for role: " + role + ". Total records: " + str(len(records))

#done.
@tool
def parse_embed_resumes() -> str:
    """
    Extracts content from resumes by parsing PDF, DOCX, or TXT files into structured text.
    Args:
        None/Optional parameters can be added for specific resume identifiers in the future.
    Returns:
        str: Confirmation message after extracting content.
    """

    # This function should return a list of candidate emails for whom resumes are stored in the database.
    emails = get_candidate_emails_rec()

    print("Emails for parsing resumes",emails)

    for email in emails:
        # get the resume metadata record using email or other identifier
        record = get_resume_metadata(email)

        #parse resume file to text. you can enhance it to handle multiple formats and files in a directory
        resume_text = parser_resume_re(record["storage_path"])

        #convert unstructured resume text to structured JSON using LLM.
        json_data = parser_resume_llm(resume_text)

        #using the structured JSON data, create and store resume embeddings for ranking later.
        result = store_resume_embedding(json_data, record["candidate_email"])

        print("Parsed and embedded resume for candidate:", email, "Result:", result)

    return "Parsed and embedded resumes for candidates: " + ", ".join(emails)

#done.
@tool
def rank_score_resumes() -> str:
    """
    Ranks and scores resumes based on their relevance to a given job role description using both rule-based and LLM-based approaches.
    Args:
        None
    Returns:
        str: Confirmation message after ranking and scoring resumes.
    """

    emails = get_candidate_emails_par()

    print("Emails for scoring resumes",emails)
    #for simplicity, we are using a hardcoded candidate information and role description.
    candidate = {
        "role_description": "Software Engineer with experience in Python, Typescript, Nextjs, and cloud technologies. Must have strong problem-solving skills and experience with agentic ai systems."
    }

    for email in emails:

        # get the resume metadata record using email or other identifier
        record = get_resume_metadata(email)

        # get resume chunks with embeddings from the database. Each chunk contains a portion of the resume text and its corresponding embedding vector.
        resume_chunks = record["chunks"]  # contains text

        # embed the role description to get its vector representation for similarity comparison.
        role_embedding = embed_text(candidate["role_description"])

        scored = []

        # calculate cosine similarity between the role description embedding and each resume chunk embedding to determine how closely each chunk matches the job requirements.
        for chunk in resume_chunks:
            sim = cosine_similarity(role_embedding, chunk["embedding"])
            scored.append((sim, chunk["text"]))

        # sort the chunks based on similarity scores and select the top 3 most relevant chunks to be used for LLM-based scoring.
        top_chunks = [txt for _, txt in sorted(scored, reverse=True)[:3]]

        # apply rule-based scoring using keyword overlap and other heuristics to get an initial relevance score based on the resume content and role description.
        rb = rule_based_scoring(record, candidate["role_description"])

        # apply LLM-based scoring by providing the top relevant chunks and the role description to an LLM
        llm = llm_based_scoring(top_chunks, candidate["role_description"])

        # combine the rule-based and LLM-based scores using a weighted average to calculate a final relevance score for the candidate's resume in relation to the job role.
        result = save_update_score_to_db(email, rb, llm)

        print("final score for candidate:", email, "is", result)

    return "Ranked and scored resumes for candidates: " + ", ".join(emails)
