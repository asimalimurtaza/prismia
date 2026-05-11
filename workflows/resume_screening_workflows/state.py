"""
workflows/hr_resume_screening/state.py

LangGraph State Schema for Resume Screening Workflow.
"""

from typing import Optional, TypedDict, Literal


class ResumeScreeningState(TypedDict):
    # ── Input ──────────────────────────────────────────────────
    source: Literal["gmail", "forms", "upload"]
    job_id: Optional[str]           # MongoDB job _id (used for upload source)
    jd_id: Optional[str]            # JD_XXXXX code (extracted from Gmail subject)
    file_path: Optional[str]        # used for direct upload via path
    file_bytes: Optional[bytes]     # used for direct upload via bytes

    # ── Fetched file ───────────────────────────────────────────
    file_name: Optional[str]
    sender_email: Optional[str]

    # ── Parsed text ────────────────────────────────────────────
    raw_text: Optional[str]

    # ── LLM extraction ─────────────────────────────────────────
    extracted_data: Optional[dict]
    extraction_retries: int

    # ── Job description ────────────────────────────────────────
    job_doc: Optional[dict]

    # ── Embeddings ─────────────────────────────────────────────
    resume_embedding: Optional[list]
    jd_embedding: Optional[list]
    semantic_similarity_score: Optional[float]

    # ── Scores ─────────────────────────────────────────────────
    skill_score: Optional[float]
    experience_score: Optional[float]
    education_score: Optional[float]
    final_score: Optional[float]
    status: Optional[Literal["shortlisted", "rejected", "invalid_application"]]
    evaluation_breakdown: Optional[dict]

    # ── LLM feedback ───────────────────────────────────────────
    llm_feedback: Optional[str]

    # ── Stored IDs ─────────────────────────────────────────────
    candidate_id: Optional[str]
    resume_id: Optional[str]
    screening_id: Optional[str]

    # ── Control flow ───────────────────────────────────────────
    invalid_application: bool       # True if no JD_ID found in Gmail subject
    error: Optional[str]
    node_logs: list