"""
LangGraph State Schema for Resume Screening Workflow
"""

from typing import Optional, TypedDict, Literal


class ResumeScreeningState(TypedDict):
    # ── Input ──────────────────────────────────────────────────
    source: Literal["gmail", "forms", "upload"]   # resume source
    job_id: str                                    # MongoDB job _id (str)
    file_path: Optional[str]                       # used for direct upload

    # ── Fetched file ───────────────────────────────────────────
    file_name: Optional[str]
    file_bytes: Optional[bytes]
    sender_email: Optional[str]                    # extracted from Gmail / Forms

    # ── Parsed text ────────────────────────────────────────────
    raw_text: Optional[str]

    # ── LLM extraction ─────────────────────────────────────────
    extracted_data: Optional[dict]                 # {skills, total_experience_years, education}
    extraction_retries: int                        # retry counter (max 1)

    # ── Job description ────────────────────────────────────────
    job_doc: Optional[dict]                        # full job document from MongoDB

    # ── Embeddings ─────────────────────────────────────────────
    resume_embedding: Optional[list]
    jd_embedding: Optional[list]
    semantic_similarity_score: Optional[float]     # 0-100

    # ── Scores ─────────────────────────────────────────────────
    skill_score: Optional[float]
    experience_score: Optional[float]
    education_score: Optional[float]
    final_score: Optional[float]
    status: Optional[Literal["shortlisted", "rejected"]]
    evaluation_breakdown: Optional[dict]

    # ── LLM feedback ───────────────────────────────────────────
    llm_feedback: Optional[str]

    # ── Stored IDs ─────────────────────────────────────────────
    candidate_id: Optional[str]
    resume_id: Optional[str]
    screening_id: Optional[str]

    # ── Control flow ───────────────────────────────────────────
    error: Optional[str]                           # set on any unrecoverable error
    node_logs: list                                # execution trace