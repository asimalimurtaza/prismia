import os
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

MINI_MODEL = os.getenv("MINI_MODEL")
if not MINI_MODEL:
    raise ValueError("MINI_MODEL is not set.")

model = ChatGroq(model=MINI_MODEL,
                     temperature=1,
                     )

def rule_based_scoring(record, role_description):
    resume_text_json = record["raw_resume_json"]
    resume_text = resume_text_json.get("summary", "") + " " + " ".join(resume_text_json.get("skills", []))
    role_text = role_description.lower()

    # Token-based overlap
    resume_words = set(resume_text.split())
    role_words = set(role_text.split())

    overlap = resume_words.intersection(role_words)
    keyword_score = len(overlap)

    # Normalize
    normalized = min(keyword_score / 20, 1)

    return round(normalized * 100, 2)

def llm_based_scoring(top_chunks, role_description):
    combined_text = "\n\n".join(top_chunks)

    prompt = f"""
    You are an expert resume evaluator.
    Score how well this resume matches the job.

    Job Description:
    {role_description}

    Relevant Resume Sections:
    {combined_text}

    Return ONLY JSON:
    {{
       "match_score": <0-100>,
       "reasoning": "<brief explanation>"
    }}
    """

    res = model.invoke([HumanMessage(content=prompt)])
    raw = res.content.strip()

    import json
    try:
        data = json.loads(raw)
        return float(data["match_score"])
    except:
        return 50.0
