"""
workflows/hr_resume_screening/workflow.py

LangGraph Resume Screening Workflow — updated with:
  - JD_ID extraction and validation for Gmail source
  - Invalid application handling (no JD_ID in subject)
  - HR upload flow uses explicit job_id from frontend
"""

import logging
from typing import Literal

from langgraph.graph import StateGraph, END

from workflows.resume_screening_workflows.state import ResumeScreeningState
from tools.hr_resume_screening.fetch_email_tool import fetch_latest_resume_from_gmail
from tools.hr_resume_screening.fetch_forms_tool import fetch_latest_resume_from_forms
from tools.hr_resume_screening.file_upload_tool import fetch_from_file_upload
from tools.hr_resume_screening.parse_tool import parse_resume
from tools.hr_resume_screening.extract_tool import extract_resume_data
from tools.hr_resume_screening.embedding_tool import compute_semantic_similarity
from tools.hr_resume_screening.scoring_tool import run_scoring
from tools.hr_resume_screening.feedback_tool import generate_feedback
from tools.hr_resume_screening.store_tool import (
    upsert_candidate, store_resume, fetch_job,
    store_screening, ensure_indexes
)
from databases.mongo_db import db

logger = logging.getLogger(__name__)


def _log(state: ResumeScreeningState, node: str, msg: str) -> list:
    entry = f"[{node}] {msg}"
    logger.info(entry)
    return state.get("node_logs", []) + [entry]


# ──────────────────────────────────────────────────────────────────────────────
# Node 1: Fetch Resume
# ──────────────────────────────────────────────────────────────────────────────

def node_fetch_resume(state: ResumeScreeningState) -> dict:
    logs = _log(state, "fetch_resume", f"Fetching from source='{state['source']}'")
    try:
        source = state["source"]
        if source == "gmail":
            result = fetch_latest_resume_from_gmail()
            logs = _log({"node_logs": logs}, "fetch_resume",
                        f"Fetched '{result['file_name']}' | jd_id={result.get('jd_id')} | "
                        f"invalid={result.get('invalid_application')}")
            return {
                "file_bytes": result["file_bytes"],
                "file_name": result["file_name"],
                "sender_email": result.get("sender_email", ""),
                "jd_id": result.get("jd_id"),
                "invalid_application": result.get("invalid_application", False),
                "node_logs": logs,
                "error": None,
            }
        elif source == "forms":
            result = fetch_latest_resume_from_forms()
        elif source == "upload":
            result = fetch_from_file_upload(
                file_path=state.get("file_path"),
                file_bytes=state.get("file_bytes"),
                file_name=state.get("file_name"),
                sender_email=state.get("sender_email", ""),
            )
        else:
            raise ValueError(f"Unknown source: '{source}'")

        logs = _log({"node_logs": logs}, "fetch_resume",
                    f"Fetched '{result['file_name']}' from {result.get('sender_email')}")
        return {
            "file_bytes": result["file_bytes"],
            "file_name": result["file_name"],
            "sender_email": result.get("sender_email", ""),
            "jd_id": state.get("jd_id"),
            "invalid_application": False,
            "node_logs": logs,
            "error": None,
        }
    except Exception as e:
        logs = _log({"node_logs": logs}, "fetch_resume", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 2: Validate JD_ID (Gmail only)
# For upload source, job_id is already known — skip validation
# ──────────────────────────────────────────────────────────────────────────────

def node_validate_jd_id(state: ResumeScreeningState) -> dict:
    logs = _log(state, "validate_jd_id", "Validating JD_ID...")

    # Upload source: job_id already set by HR, skip this node
    if state["source"] == "upload":
        logs = _log({"node_logs": logs}, "validate_jd_id",
                    "Upload source — skipping JD_ID validation")
        return {"node_logs": logs, "invalid_application": False}

    # Gmail/Forms: check if JD_ID was found
    if state.get("invalid_application") or not state.get("jd_id"):
        logs = _log({"node_logs": logs}, "validate_jd_id",
                    "No JD_ID found in email subject → marking as invalid_application")
        return {
            "invalid_application": True,
            "status": "invalid_application",
            "node_logs": logs,
        }

    # JD_ID found — look up the job in MongoDB
    jd_id = state["jd_id"]
    job = db.jobs.find_one({"jd_id": jd_id, "is_active": True})

    if not job:
        logs = _log({"node_logs": logs}, "validate_jd_id",
                    f"JD_ID '{jd_id}' not found in MongoDB → invalid_application")
        return {
            "invalid_application": True,
            "status": "invalid_application",
            "node_logs": logs,
        }

    job_id = str(job["_id"])
    logs = _log({"node_logs": logs}, "validate_jd_id",
                f"JD_ID '{jd_id}' matched job: '{job.get('title')}' ({job_id})")
    return {
        "job_id": job_id,
        "invalid_application": False,
        "node_logs": logs,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Node 3: Parse Resume
# ──────────────────────────────────────────────────────────────────────────────

def node_parse_resume(state: ResumeScreeningState) -> dict:
    logs = _log(state, "parse_resume", f"Parsing '{state.get('file_name')}'")
    try:
        raw_text = parse_resume(state["file_bytes"], state["file_name"])
        logs = _log({"node_logs": logs}, "parse_resume", f"Parsed {len(raw_text)} characters")
        return {"raw_text": raw_text, "node_logs": logs, "error": None}
    except Exception as e:
        logs = _log({"node_logs": logs}, "parse_resume", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 4: Extract Data (LLM)
# ──────────────────────────────────────────────────────────────────────────────

def node_extract_data(state: ResumeScreeningState) -> dict:
    attempt = state.get("extraction_retries", 0)
    logs = _log(state, "extract_data", f"LLM extraction attempt #{attempt + 1}")
    try:
        extracted = extract_resume_data(state["raw_text"])
        logs = _log({"node_logs": logs}, "extract_data",
                    f"Extracted: {extracted.get('full_name')}, "
                    f"skills={len(extracted.get('skills', []))}, "
                    f"exp={extracted.get('total_experience_years')}y")
        return {
            "extracted_data": extracted,
            "extraction_retries": attempt + 1,
            "node_logs": logs,
            "error": None,
        }
    except ValueError as e:
        logs = _log({"node_logs": logs}, "extract_data", f"Extraction failed: {e}")
        return {
            "extracted_data": None,
            "extraction_retries": attempt + 1,
            "node_logs": logs,
            "error": str(e),
        }


def route_after_extraction(state: ResumeScreeningState) -> Literal["fetch_job", "extract_data", "handle_error"]:
    if state.get("extracted_data"):
        return "fetch_job"
    if state.get("extraction_retries", 0) < 2:
        return "extract_data"
    return "handle_error"


# ──────────────────────────────────────────────────────────────────────────────
# Node 5: Fetch Job
# ──────────────────────────────────────────────────────────────────────────────

def node_fetch_job(state: ResumeScreeningState) -> dict:
    logs = _log(state, "fetch_job", f"Fetching job_id='{state.get('job_id')}'")
    try:
        job_doc = fetch_job(state["job_id"])
        if not job_doc:
            raise ValueError(f"Job '{state['job_id']}' not found in MongoDB.")
        logs = _log({"node_logs": logs}, "fetch_job", f"Loaded job: '{job_doc.get('title')}'")
        return {"job_doc": job_doc, "node_logs": logs, "error": None}
    except Exception as e:
        logs = _log({"node_logs": logs}, "fetch_job", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 6: Compute Embeddings
# ──────────────────────────────────────────────────────────────────────────────

def node_compute_embeddings(state: ResumeScreeningState) -> dict:
    logs = _log(state, "compute_embeddings", "Generating embeddings...")
    try:
        jd_text = state["job_doc"]["description"]
        result = compute_semantic_similarity(state["raw_text"], jd_text)
        logs = _log({"node_logs": logs}, "compute_embeddings",
                    f"Semantic similarity: {result['similarity_score']}")
        return {
            "resume_embedding": result["resume_embedding"],
            "jd_embedding": result["jd_embedding"],
            "semantic_similarity_score": result["similarity_score"],
            "node_logs": logs,
            "error": None,
        }
    except Exception as e:
        logs = _log({"node_logs": logs}, "compute_embeddings", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 7: Score Resume
# ──────────────────────────────────────────────────────────────────────────────

def node_score_resume(state: ResumeScreeningState) -> dict:
    logs = _log(state, "score_resume", "Running deterministic scoring...")
    try:
        result = run_scoring(
            extracted_data=state["extracted_data"],
            job_doc=state["job_doc"],
            semantic_similarity_score=state["semantic_similarity_score"],
        )
        logs = _log({"node_logs": logs}, "score_resume",
                    f"Final score={result['final_score']} → {result['status']}")
        return {
            "skill_score": result["skill_score"],
            "experience_score": result["experience_score"],
            "education_score": result["education_score"],
            "final_score": result["final_score"],
            "status": result["status"],
            "evaluation_breakdown": result["evaluation_breakdown"],
            "node_logs": logs,
            "error": None,
        }
    except Exception as e:
        logs = _log({"node_logs": logs}, "score_resume", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 8: Generate Feedback
# ──────────────────────────────────────────────────────────────────────────────

def node_generate_feedback(state: ResumeScreeningState) -> dict:
    logs = _log(state, "generate_feedback", "Generating LLM feedback...")
    try:
        scores = {
            "skill_score": state["skill_score"],
            "experience_score": state["experience_score"],
            "education_score": state["education_score"],
            "semantic_similarity_score": state["semantic_similarity_score"],
            "final_score": state["final_score"],
            "evaluation_breakdown": state.get("evaluation_breakdown", {}),
        }
        feedback = generate_feedback(
            scores=scores,
            extracted_data=state["extracted_data"],
            job_doc=state["job_doc"],
            status=state["status"],
        )
        logs = _log({"node_logs": logs}, "generate_feedback", "Feedback generated.")
        return {"llm_feedback": feedback, "node_logs": logs}
    except Exception as e:
        logs = _log({"node_logs": logs}, "generate_feedback", f"ERROR: {e}")
        return {"llm_feedback": "Feedback generation failed.", "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 9: Store Results
# ──────────────────────────────────────────────────────────────────────────────

def node_store_results(state: ResumeScreeningState) -> dict:
    logs = _log(state, "store_results", "Persisting to MongoDB...")
    try:
        extracted = state["extracted_data"]
        email = extracted.get("email") or state.get("sender_email", "")
        if not email:
            raise ValueError("No email found in extracted data or state.")

        candidate_id, is_new = upsert_candidate(
            email=email,
            full_name=extracted.get("full_name", "Unknown"),
            phone=extracted.get("phone"),
            source=state["source"],
        )
        logs = _log({"node_logs": logs}, "store_results",
                    f"Candidate {'created' if is_new else 'reused'}: {candidate_id}")

        resume_id = store_resume(
            candidate_id=candidate_id,
            raw_text=state["raw_text"],
            file_name=state["file_name"],
            file_source=state["source"],
            parsed_data={
                "skills": extracted.get("skills", []),
                "total_experience_years": extracted.get("total_experience_years", 0),
                "education": extracted.get("education", ""),
            },
            embedding=state.get("resume_embedding"),
        )
        logs = _log({"node_logs": logs}, "store_results", f"Resume stored: {resume_id}")

        scores = {
            "skill_score": state["skill_score"],
            "experience_score": state["experience_score"],
            "education_score": state["education_score"],
            "semantic_similarity_score": state["semantic_similarity_score"],
            "final_score": state["final_score"],
        }
        screening_id = store_screening(
            candidate_id=candidate_id,
            job_id=state["job_id"],
            resume_id=resume_id,
            scores=scores,
            status=state["status"],
            evaluation_breakdown=state.get("evaluation_breakdown", {}),
            llm_feedback=state.get("llm_feedback", ""),
            resume_embedding=state.get("resume_embedding"),
            jd_embedding=state.get("jd_embedding"),
        )
        logs = _log({"node_logs": logs}, "store_results",
                    f"Screening stored: {screening_id} → {state['status']}")
        return {
            "candidate_id": candidate_id,
            "resume_id": resume_id,
            "screening_id": screening_id,
            "node_logs": logs,
            "error": None,
        }
    except Exception as e:
        logs = _log({"node_logs": logs}, "store_results", f"ERROR: {e}")
        return {"error": str(e), "node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Node 10: Handle Invalid Application
# ──────────────────────────────────────────────────────────────────────────────

def node_invalid_application(state: ResumeScreeningState) -> dict:
    logs = _log(state, "invalid_application",
                "Email rejected: no valid JD_ID found in subject line.")
    return {
        "status": "invalid_application",
        "llm_feedback": (
            "This application was automatically rejected because no valid Job ID "
            "(JD_XXXXX) was found in the email subject line. "
            "Please reapply with the correct Job ID in your email subject."
        ),
        "node_logs": logs,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Node 11: Handle Error
# ──────────────────────────────────────────────────────────────────────────────

def node_handle_error(state: ResumeScreeningState) -> dict:
    error_msg = state.get("error", "Unknown error")
    logs = _log(state, "handle_error", f"Workflow failed: {error_msg}")
    logger.error(f"[handle_error] Terminal error: {error_msg}")
    return {"node_logs": logs}


# ──────────────────────────────────────────────────────────────────────────────
# Routing helpers
# ──────────────────────────────────────────────────────────────────────────────

def route_on_error(node_name: str):
    def _route(state: ResumeScreeningState):
        if state.get("error"):
            return "handle_error"
        return "continue"
    return _route


def route_after_validate(state: ResumeScreeningState) -> str:
    if state.get("invalid_application"):
        return "invalid_application"
    return "parse_resume"


# ──────────────────────────────────────────────────────────────────────────────
# Build Graph
# ──────────────────────────────────────────────────────────────────────────────

def build_workflow() -> StateGraph:
    ensure_indexes()
    graph = StateGraph(ResumeScreeningState)

    # Add all nodes
    graph.add_node("fetch_resume", node_fetch_resume)
    graph.add_node("validate_jd_id", node_validate_jd_id)
    graph.add_node("parse_resume", node_parse_resume)
    graph.add_node("extract_data", node_extract_data)
    graph.add_node("fetch_job", node_fetch_job)
    graph.add_node("compute_embeddings", node_compute_embeddings)
    graph.add_node("score_resume", node_score_resume)
    graph.add_node("generate_feedback", node_generate_feedback)
    graph.add_node("store_results", node_store_results)
    graph.add_node("invalid_application", node_invalid_application)
    graph.add_node("handle_error", node_handle_error)

    graph.set_entry_point("fetch_resume")

    # fetch_resume → validate_jd_id (or error)
    graph.add_conditional_edges(
        "fetch_resume",
        route_on_error("fetch_resume"),
        {"continue": "validate_jd_id", "handle_error": "handle_error"},
    )
    # validate_jd_id → parse_resume (valid) or invalid_application
    graph.add_conditional_edges(
        "validate_jd_id",
        route_after_validate,
        {"parse_resume": "parse_resume", "invalid_application": "invalid_application"},
    )
    # parse_resume → extract_data (or error)
    graph.add_conditional_edges(
        "parse_resume",
        route_on_error("parse_resume"),
        {"continue": "extract_data", "handle_error": "handle_error"},
    )
    # extract_data → retry / fetch_job / error
    graph.add_conditional_edges(
        "extract_data",
        route_after_extraction,
        {"fetch_job": "fetch_job", "extract_data": "extract_data", "handle_error": "handle_error"},
    )
    graph.add_conditional_edges(
        "fetch_job",
        route_on_error("fetch_job"),
        {"continue": "compute_embeddings", "handle_error": "handle_error"},
    )
    graph.add_conditional_edges(
        "compute_embeddings",
        route_on_error("compute_embeddings"),
        {"continue": "score_resume", "handle_error": "handle_error"},
    )
    graph.add_conditional_edges(
        "score_resume",
        route_on_error("score_resume"),
        {"continue": "generate_feedback", "handle_error": "handle_error"},
    )
    graph.add_edge("generate_feedback", "store_results")
    graph.add_conditional_edges(
        "store_results",
        route_on_error("store_results"),
        {"continue": END, "handle_error": "handle_error"},
    )
    graph.add_edge("invalid_application", END)
    graph.add_edge("handle_error", END)

    return graph.compile()


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

def run_resume_screening(
    source: str,
    job_id: str = None,
    file_path: str = None,
    file_bytes: bytes = None,
    file_name: str = None,
    sender_email: str = "",
) -> dict:
    app = build_workflow()

    initial_state: ResumeScreeningState = {
        "source": source,
        "job_id": job_id,
        "jd_id": None,
        "file_path": file_path,
        "file_bytes": file_bytes,
        "file_name": file_name,
        "sender_email": sender_email,
        "raw_text": None,
        "extracted_data": None,
        "extraction_retries": 0,
        "job_doc": None,
        "resume_embedding": None,
        "jd_embedding": None,
        "semantic_similarity_score": None,
        "skill_score": None,
        "experience_score": None,
        "education_score": None,
        "final_score": None,
        "status": None,
        "evaluation_breakdown": None,
        "llm_feedback": None,
        "candidate_id": None,
        "resume_id": None,
        "screening_id": None,
        "invalid_application": False,
        "error": None,
        "node_logs": [],
    }

    logger.info(f"[workflow] Starting: source={source}, job_id={job_id}")
    final_state = app.invoke(initial_state)
    logger.info(f"[workflow] Done. status={final_state.get('status')}, "
                f"score={final_state.get('final_score')}")
    return final_state
