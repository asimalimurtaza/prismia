from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq



model = ChatGroq(model="llama-3.1-8b-instant",
                     temperature=1,
                     )

def rule_based_scoring(metadata, embedding, role_description):
    resume_text = metadata["text"].lower()
    role_text = role_description.lower()

    # Token-based overlap
    resume_words = set(resume_text.split())
    role_words = set(role_text.split())

    overlap = resume_words.intersection(role_words)
    keyword_score = len(overlap)

    # Normalize
    normalized = min(keyword_score / 20, 1)

    return round(normalized * 100, 2)



def llm_based_scoring(metadata, embedding, role_description):
    prompt = f"""
    You are an expert technical recruiter. Score how well this resume matches the following role.

    Role:
    {role_description}

    Resume:
    {metadata['text']}

    Return ONLY a JSON object:
    {{
      "match_score": <0-100>,
      "reasoning": "<short explanation>"
    }}
    """

    res = model.invoke([HumanMessage(content=prompt)])

    raw = res.content.strip()

    # Convert safely
    try:
        import json
        obj = json.loads(raw)
        return float(obj["match_score"])
    except:
        # Fallback in case of LLM stupidity
        return 60.0
