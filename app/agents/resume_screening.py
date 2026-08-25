import json
from app.agents.base_agent import BaseAgentGraph
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool
from app.core.database.mongo import resumes_collection
from app.core.utils.embeddings import embed_text
from app.core.utils.similarity import cosine_similarity


@tool
def search_top_candidates(job_description: str, top_n: int = 5) -> str:
    """
    Semantically screens candidate resumes stored in MongoDB against a job description.
    """
    if not job_description:
        return "Job description is empty."

    jd_vector = embed_text(job_description)
    cursor = resumes_collection.find({"chunks": {"$exists": True}})

    results = []
    for doc in cursor:
        candidate_email = doc.get("candidate_email", "Unknown")
        chunks = doc.get("chunks", [])

        best_score = 0.0
        for chunk in chunks:
            vec = chunk.get("embedding", [])
            if vec and len(vec) == len(jd_vector):
                score = cosine_similarity(jd_vector, vec)
                if score > best_score:
                    best_score = score

        results.append({
            "candidate_email": candidate_email,
            "match_score": round(best_score * 100, 2),
            "raw_resume": doc.get("raw_resume_json", {})
        })

    results.sort(key=lambda x: x["match_score"], reverse=True)
    return json.dumps(results[:top_n], indent=2)


@tool
def parse_and_index_resume(email: str, resume_text: str) -> str:
    """
    Indexes a candidate's resume text into MongoDB vector embeddings store.
    """
    if not email or not resume_text:
        return "Email and resume text are required."

    embedding = embed_text(resume_text)
    chunk = {
        "section": "full_text",
        "text": resume_text,
        "embedding": embedding
    }

    resumes_collection.update_one(
        {"candidate_email": email},
        {
            "$set": {
                "candidate_email": email,
                "chunks": [chunk],
                "status": "indexed"
            }
        },
        upsert=True
    )
    return f"Successfully indexed resume for {email} into vector database."


class ResumeScreeningAgent(BaseAgentGraph):
    def __init__(self, llm: BaseChatModel):
        tools = [search_top_candidates, parse_and_index_resume]
        super().__init__(llm, tools, name="ResumeScreeningAgent")
