"""
tools/hr_resume_screening/scoring_tool.py

Deterministic scoring logic — NO LLM involved.

Weights:
  Skills match          40%
  Experience            25%
  Education             15%
  Semantic similarity   20%

Threshold:
  final_score >= 70 → shortlisted
  final_score  < 70 → rejected
"""

import logging
from typing import Tuple

logger = logging.getLogger(__name__)

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "skill": 0.40,
    "experience": 0.25,
    "education": 0.15,
    "semantic": 0.20,
}

SHORTLIST_THRESHOLD = 70.0

# Education levels (higher index = higher qualification)
EDUCATION_LEVELS = [
    "high school",
    "diploma",
    "associate",
    "bachelor",
    "master",
    "mba",
    "phd",
    "doctorate",
]


def _normalize_edu(text: str) -> str:
    t = text.lower()
    for level in reversed(EDUCATION_LEVELS):
        if level in t:
            return level
    return ""


def _education_rank(text: str) -> int:
    normalized = _normalize_edu(text)
    try:
        return EDUCATION_LEVELS.index(normalized)
    except ValueError:
        return -1


def score_skills(candidate_skills: list, required_skills: list) -> Tuple[float, dict]:
    """
    Score skill match as percentage of required skills covered.

    Returns:
        (score 0-100, breakdown dict)
    """
    if not required_skills:
        return 100.0, {"matched_skills": [], "missing_skills": [], "match_ratio": 1.0}

    candidate_lower = {s.lower().strip() for s in candidate_skills}
    required_lower = [s.lower().strip() for s in required_skills]

    matched = [s for s in required_lower if s in candidate_lower]
    missing = [s for s in required_lower if s not in candidate_lower]

    ratio = len(matched) / len(required_lower)
    score = round(ratio * 100, 2)

    logger.debug(f"[scoring_tool] Skills: matched={matched}, missing={missing}, score={score}")
    return score, {
        "matched_skills": matched,
        "missing_skills": missing,
        "match_ratio": ratio,
    }


def score_experience(candidate_years: float, required_years: float) -> Tuple[float, float]:
    """
    Score experience on a 0-100 scale.
    Full marks if candidate meets or exceeds requirement.
    Proportional deduction if below requirement.

    Returns:
        (score 0-100, gap in years)
    """
    if required_years <= 0:
        return 100.0, 0.0

    gap = max(0.0, required_years - candidate_years)
    if candidate_years >= required_years:
        score = 100.0
    else:
        score = round((candidate_years / required_years) * 100, 2)

    logger.debug(f"[scoring_tool] Experience: candidate={candidate_years}y, required={required_years}y, score={score}")
    return score, gap


def score_education(candidate_edu: str, required_edu: str) -> Tuple[float, bool]:
    """
    Score education by comparing levels.
    Full marks if candidate meets or exceeds required level.

    Returns:
        (score 0-100, is_match bool)
    """
    cand_rank = _education_rank(candidate_edu)
    req_rank = _education_rank(required_edu)

    if req_rank < 0:
        # No specific requirement — full marks
        return 100.0, True

    if cand_rank >= req_rank:
        return 100.0, True

    if cand_rank < 0:
        # Education level not recognized
        return 0.0, False

    # Partial credit: proportional to closeness
    score = round((cand_rank / req_rank) * 100, 2)
    logger.debug(f"[scoring_tool] Education: candidate='{candidate_edu}' (rank {cand_rank}), "
                 f"required='{required_edu}' (rank {req_rank}), score={score}")
    return score, False


def compute_final_score(
    skill_score: float,
    experience_score: float,
    education_score: float,
    semantic_score: float,
) -> float:
    """Compute the weighted final score (0-100)."""
    final = (
        skill_score * WEIGHTS["skill"]
        + experience_score * WEIGHTS["experience"]
        + education_score * WEIGHTS["education"]
        + semantic_score * WEIGHTS["semantic"]
    )
    return round(final, 2)


def run_scoring(extracted_data: dict, job_doc: dict, semantic_similarity_score: float) -> dict:
    """
    Run full deterministic scoring pipeline.

    Args:
        extracted_data:           LLM-extracted resume fields.
        job_doc:                  Job document from MongoDB.
        semantic_similarity_score: Pre-computed cosine similarity score (0-100).

    Returns:
        {
            "skill_score": float,
            "experience_score": float,
            "education_score": float,
            "semantic_similarity_score": float,
            "final_score": float,
            "status": "shortlisted" | "rejected",
            "evaluation_breakdown": dict,
        }
    """
    candidate_skills = extracted_data.get("skills", [])
    candidate_exp = float(extracted_data.get("total_experience_years", 0))
    candidate_edu = extracted_data.get("education", "")

    required_skills = job_doc.get("required_skills", [])
    required_exp = float(job_doc.get("min_experience_years", 0))
    required_edu = job_doc.get("education_requirement", "")

    # Individual scores
    skill_score, skill_breakdown = score_skills(candidate_skills, required_skills)
    exp_score, exp_gap = score_experience(candidate_exp, required_exp)
    edu_score, edu_match = score_education(candidate_edu, required_edu)

    # Final composite score
    final_score = compute_final_score(skill_score, exp_score, edu_score, semantic_similarity_score)

    status = "shortlisted" if final_score >= SHORTLIST_THRESHOLD else "rejected"

    evaluation_breakdown = {
        **skill_breakdown,
        "experience_gap": exp_gap,
        "education_match": edu_match,
        "score_weights": WEIGHTS,
    }

    logger.info(
        f"[scoring_tool] Scores — skill={skill_score}, exp={exp_score}, "
        f"edu={edu_score}, semantic={semantic_similarity_score}, "
        f"final={final_score} → {status}"
    )

    return {
        "skill_score": skill_score,
        "experience_score": exp_score,
        "education_score": edu_score,
        "semantic_similarity_score": semantic_similarity_score,
        "final_score": final_score,
        "status": status,
        "evaluation_breakdown": evaluation_breakdown,
    }
