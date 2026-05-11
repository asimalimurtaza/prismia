"""
tools/hr_resume_screening/extract_jd_tool.py

Uses an LLM (via Groq) to extract structured data from job description text.

Output schema:
{
  "title": str,
  "required_skills": list[str],
  "min_experience_years": float,
  "education_requirement": str
}
"""

import os
import json
import logging
import re

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

MODEL = os.getenv("MODEL", "llama3-70b-8192")

SYSTEM_PROMPT = """You are a job description parser. You must respond with ONLY a JSON object. Nothing else.

No markdown. No explanation. No preamble. No text before or after the JSON.
Your entire response must start with { and end with }

Extract this exact JSON structure:
{
  "title": "string",
  "required_skills": ["array", "of", "skills"],
  "min_experience_years": 0.0,
  "education_requirement": "string"
}

Rules:
- Start your response with { immediately
- required_skills must be an array
- min_experience_years must be a number
- If experience not clearly mentioned, estimate conservatively (e.g. 1-2 years → 1.5)
- If education not found, return "Not specified"
"""


def _clean_json_string(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


def _validate_extracted(data: dict) -> None:
    required = ["title", "required_skills", "min_experience_years", "education_requirement"]

    for field in required:
        if field not in data:
            raise ValueError(f"Missing required field: '{field}'")

    if not isinstance(data["required_skills"], list):
        raise ValueError("'required_skills' must be a list")

    if not isinstance(data["min_experience_years"], (int, float)):
        raise ValueError("'min_experience_years' must be a number")


def extract_jd_data(raw_text: str) -> dict:
    """
    Extract structured job description data from raw text using an LLM.
    """
    logger.info("[extract_jd_tool] Calling LLM for JD extraction...")

    llm = ChatGroq(
        api_key=os.getenv("GROQ_API_KEY"),
        model=MODEL,
        temperature=0,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(
            content=f"Parse this job description and return ONLY the JSON object:\n\n{raw_text[:6000]}"
        ),
    ]

    response = llm.invoke(messages)
    raw_output = response.content

    logger.debug(f"[extract_jd_tool] Raw LLM output: {raw_output[:500]}")

    cleaned = _clean_json_string(raw_output)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}\nOutput: {cleaned[:300]}")

    _validate_extracted(data)

    # Normalize
    data["required_skills"] = [
        s.strip() for s in data["required_skills"]
        if isinstance(s, str) and s.strip()
    ]

    data["min_experience_years"] = float(data["min_experience_years"])

    data["title"] = data["title"].strip()
    data["education_requirement"] = data.get("education_requirement", "Not specified").strip()

    logger.info(
        f"[extract_jd_tool] Extracted: title='{data['title']}', "
        f"skills={len(data['required_skills'])}, exp={data['min_experience_years']}y"
    )

    return data