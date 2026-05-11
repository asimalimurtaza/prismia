"""
tools/hr_resume_screening/feedback_tool.py

Uses an LLM to generate a short, professional screening feedback paragraph.
Feedback is strictly grounded in score data — no hallucination.
Uses the MINI_MODEL for cost efficiency.
"""

import os
import logging

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

MINI_MODEL = os.getenv("MINI_MODEL", "llama3-8b-8192")

SYSTEM_PROMPT = """You are an HR screening assistant writing professional candidate feedback.

You will receive scoring data. Write a concise (3-4 sentences) professional evaluation summary.

Rules:
- Base your feedback ONLY on the provided scoring data. Do not invent details.
- Be factual, respectful, and constructive.
- Mention specific score areas (skills, experience, education, relevance).
- Conclude with the screening decision (shortlisted or rejected) and a brief reason.
- Do not use any placeholders like [candidate name].
"""


def generate_feedback(scores: dict, extracted_data: dict, job_doc: dict, status: str) -> str:
    """
    Generate short professional screening feedback using the mini LLM.

    Args:
        scores:         Dict with skill_score, experience_score, education_score,
                        semantic_similarity_score, final_score.
        extracted_data: LLM-extracted resume fields.
        job_doc:        Job document from MongoDB.
        status:         "shortlisted" or "rejected"

    Returns:
        Plain text feedback string.
    """
    logger.info("[feedback_tool] Generating LLM feedback...")

    prompt = f"""
Candidate Screening Results for: {job_doc.get('title', 'the role')}

Scores (out of 100):
- Skills Match:         {scores['skill_score']} (matched {len(scores.get('evaluation_breakdown', {}).get('matched_skills', []))} of {len(job_doc.get('required_skills', []))} required skills)
- Experience:           {scores['experience_score']} (candidate has {extracted_data.get('total_experience_years', 0)} years, required: {job_doc.get('min_experience_years', 0)} years)
- Education:            {scores['education_score']} (candidate: {extracted_data.get('education', 'N/A')}, required: {job_doc.get('education_requirement', 'N/A')})
- Semantic Relevance:   {scores['semantic_similarity_score']} (resume-to-JD similarity)
- Final Weighted Score: {scores['final_score']}

Decision: {status.upper()}

Write 3-4 sentences of professional HR feedback based strictly on these numbers.
"""

    llm = ChatGroq(
        api_key=os.getenv("GROQ_API_KEY"),
        model=MINI_MODEL,
        temperature=0.3,
        max_tokens=300,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]

    response = llm.invoke(messages)
    feedback = response.content.strip()

    logger.info(f"[feedback_tool] Generated feedback ({len(feedback)} chars)")
    return feedback
