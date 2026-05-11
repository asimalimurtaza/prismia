"""
tools/hr_resume_screening/embedding_tool.py

Generates text embeddings using sentence-transformers directly
(no langchain-huggingface wrapper needed — uses sentence-transformers==5.2.2
and scikit-learn==1.8.0 which are both in your requirements.txt).

Cosine similarity computed via sklearn for consistency with your stack.
"""

import os
import logging
from typing import List

import numpy as np

logger = logging.getLogger(__name__)

# Strip "sentence-transformers/" prefix if present — SentenceTransformer
# accepts both "all-MiniLM-L6-v2" and "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
HF_TOKEN = os.getenv("HF_TOKEN")

_embedder = None  # module-level singleton


def _get_embedder():
    """Lazy-load the SentenceTransformer model (cached after first call)."""
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer

        logger.info(f"[embedding_tool] Loading embedding model: {EMBEDDING_MODEL}")
        _embedder = SentenceTransformer(
            EMBEDDING_MODEL,
            token=HF_TOKEN or None,
        )
        logger.info("[embedding_tool] Embedding model ready.")
    return _embedder


def generate_embedding(text: str) -> List[float]:
    """
    Generate a normalized embedding vector for a text string.

    Uses SentenceTransformer.encode() which returns a numpy array.
    normalize_embeddings=True ensures cosine similarity == dot product.

    Args:
        text: Input text (resume or job description).

    Returns:
        List of floats (embedding vector).
    """
    if not text or not text.strip():
        raise ValueError("[embedding_tool] Cannot embed empty text.")

    model = _get_embedder()
    # Truncate to avoid memory issues on very long resumes
    text = text[:4000]
    vector = model.encode(text, normalize_embeddings=True)
    result = vector.tolist()
    logger.info(f"[embedding_tool] Generated embedding dim={len(result)}")
    return result


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """
    Compute cosine similarity using sklearn (already in your requirements).

    Returns:
        Float in [0.0, 1.0]
    """
    from sklearn.metrics.pairwise import cosine_similarity as sk_cosine

    a = np.array(vec_a, dtype=np.float32).reshape(1, -1)
    b = np.array(vec_b, dtype=np.float32).reshape(1, -1)
    score = float(sk_cosine(a, b)[0][0])
    return max(0.0, min(1.0, score))


def compute_semantic_similarity(resume_text: str, jd_text: str) -> dict:
    """
    Generate embeddings for resume and JD, then compute cosine similarity.

    Args:
        resume_text: Raw or summarized resume text.
        jd_text:     Job description text.

    Returns:
        {
            "resume_embedding": List[float],
            "jd_embedding": List[float],
            "similarity_score": float (0-100),
        }
    """
    logger.info("[embedding_tool] Computing semantic similarity...")

    resume_embedding = generate_embedding(resume_text)
    jd_embedding = generate_embedding(jd_text)

    similarity = cosine_similarity(resume_embedding, jd_embedding)
    similarity_score = round(similarity * 100, 2)

    logger.info(f"[embedding_tool] Semantic similarity score: {similarity_score}")
    return {
        "resume_embedding": resume_embedding,
        "jd_embedding": jd_embedding,
        "similarity_score": similarity_score,
    }
