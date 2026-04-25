"""
tools/resume_screening/extract_tool.py

Uses an LLM (via Groq) to extract structured data from raw resume text.
Output schema:
  {
    "full_name": str,
    "email": str,
    "phone": str | null,
    "skills": list[str],
    "total_experience_years": float,
    "education": str
  }

Validates JSON output and raises ValueError on failure (caller may retry once).
"""

import os
import json
import logging
import re

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

MODEL = os.getenv("MODEL", "llama3-70b-8192")

SYSTEM_PROMPT = """You are a resume parsing assistant. Extract structured information from the resume text.

Return ONLY a valid JSON object with exactly these keys:
{
  "full_name": "string",
  "email": "string (extract email address)",
  "phone": "string or null",
  "skills": ["array", "of", "technical", "and", "soft", "skills"],
  "total_experience_years": 0.0,
  "education": "Highest degree obtained, e.g. Bachelor of Computer Science"
}

Rules:
- Return ONLY the JSON object. No markdown, no explanation, no preamble.
- skills must be an array of strings even if only one skill.
- total_experience_years must be a number (float). If unclear, estimate from job dates.
- education must be a single descriptive string of the highest qualification.
- If email is not found, use empty string "".
"""


def _clean_json_string(raw: str) -> str:
    """Strip markdown code fences if present."""
    raw = raw.strip()
    # Remove ```json ... ``` or ``` ... ```
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


def _validate_extracted(data: dict) -> None:
    """Raise ValueError if required fields are missing or wrong types."""
    required = ["full_name", "email", "skills", "total_experience_years", "education"]
    for field in required:
        if field not in data:
            raise ValueError(f"Missing required field: '{field}'")
    if not isinstance(data["skills"], list):
        raise ValueError("'skills' must be a list")
    if not isinstance(data["total_experience_years"], (int, float)):
        raise ValueError("'total_experience_years' must be a number")


def extract_resume_data(raw_text: str) -> dict:
    """
    Extract structured resume data from raw text using an LLM.

    Args:
        raw_text: Plain text content of the resume.

    Returns:
        Validated dict with keys: full_name, email, phone, skills,
        total_experience_years, education.

    Raises:
        ValueError: if LLM output is invalid JSON or fails validation.
    """
    logger.info("[extract_tool] Calling LLM for structured extraction...")

    llm = ChatGroq(
        api_key=os.getenv("GROQ_API_KEY"),
        model=MODEL,
        temperature=0,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"RESUME TEXT:\n\n{raw_text[:6000]}"),  # cap to avoid token limit
    ]

    response = llm.invoke(messages)
    raw_output = response.content

    logger.debug(f"[extract_tool] Raw LLM output: {raw_output[:500]}")

    cleaned = _clean_json_string(raw_output)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}\nOutput: {cleaned[:300]}")

    _validate_extracted(data)

    # Normalize
    data["skills"] = [s.strip() for s in data["skills"] if isinstance(s, str) and s.strip()]
    data["total_experience_years"] = float(data["total_experience_years"])
    data["email"] = data.get("email", "").lower().strip()
    data["phone"] = data.get("phone") or None

    logger.info(
        f"[extract_tool] Extracted: name='{data['full_name']}', "
        f"skills={len(data['skills'])}, exp={data['total_experience_years']}y"
    )
    return data
