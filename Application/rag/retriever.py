"""
retriever.py
-------------
High-level retrieval module for GrievAI RAG pipeline.

Exposes two public functions that Step 5 (Flask app) will call:

    retrieve_policy(query, department, top_k=3)
        → returns relevant policy/FAQ/template chunks for a complaint

    retrieve_similar_complaints(query, department, top_k=5)
        → returns past resolved complaints similar to the current one

Also exposes:

    retrieve_combined(query, department)
        → merges both collections, deduplicates, returns ranked results
        → used by the LLM generator in Step 4

Internal flow:
    query text
        │
        ▼ (embed once, reuse vector for both collections)
    query_vector (384-dim)
        │
        ├──▶ cosine search → policy_docs      (filtered by department)
        │
        └──▶ cosine search → resolved_complaints (filtered by department)
"""

import os
import sys
from typing import List, Dict, Any, Optional

# ── Path setup ───────────────────────────────────────────────────────────────
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _APP_DIR)

from rag.vector_store import VectorStore, _get_model
import numpy as np

# ── Singleton store ──────────────────────────────────────────────────────────
_STORE: Optional[VectorStore] = None

def _get_store() -> VectorStore:
    global _STORE
    if _STORE is None:
        _STORE = VectorStore()
    return _STORE


# ── Score thresholds ─────────────────────────────────────────────────────────
POLICY_MIN_SCORE    = 0.25   # below this → chunk is not relevant enough
COMPLAINT_MIN_SCORE = 0.30   # resolved complaints need higher bar (more noisy)


# ── Source labels for UI display ─────────────────────────────────────────────
SOURCE_LABELS = {
    "policy.txt"              : "Policy Document",
    "faq.txt"                 : "FAQ",
    "resolution_templates.txt": "Resolution Template",
    "resolved_cases.txt"      : "Past Resolved Case",
}


def _label(source: str) -> str:
    return SOURCE_LABELS.get(source, source)


def _embed_query(query: str) -> np.ndarray:
    """Embed a query string once — reused across both collections."""
    model = _get_model()
    return model.encode(query, convert_to_numpy=True).astype("float32")


# ─────────────────────────────────────────────────────────────────────────────
#  PUBLIC FUNCTION 1 — Policy / FAQ retrieval
# ─────────────────────────────────────────────────────────────────────────────

def retrieve_policy(
    query      : str,
    department : str,
    top_k      : int = 3,
) -> List[Dict[str, Any]]:
    """
    Retrieve the most relevant policy / FAQ / template chunks for a complaint.

    Args:
        query      : complaint text (or a derived search query)
        department : department label key e.g. 'RBI', 'RailMinIndia'
        top_k      : number of chunks to return (default 3)

    Returns:
        List of result dicts, each containing:
            text        — the chunk text
            score       — cosine similarity (0–1)
            source      — filename it came from
            source_label— human-readable label (FAQ, Policy Document, etc.)
            department  — department key
            chunk_id    — internal index
    """
    store   = _get_store()
    results = store.search(
        collection  = "policy_docs",
        query       = query,
        top_k       = top_k,
        filter_dept = department,
    )

    # Filter by minimum score threshold
    results = [r for r in results if r["score"] >= POLICY_MIN_SCORE]

    # Enrich with human-readable source label
    for r in results:
        r["source_label"] = _label(r["source"])

    return results


# ─────────────────────────────────────────────────────────────────────────────
#  PUBLIC FUNCTION 2 — Similar resolved complaints retrieval
# ─────────────────────────────────────────────────────────────────────────────

def retrieve_similar_complaints(
    query      : str,
    department : str,
    top_k      : int = 5,
) -> List[Dict[str, Any]]:
    """
    Retrieve past resolved complaints similar to the current one.

    Args:
        query      : complaint text
        department : department label key
        top_k      : number of similar cases to return (default 5)

    Returns:
        List of result dicts with same structure as retrieve_policy(),
        plus similarity_pct — score expressed as a percentage string.
    """
    store   = _get_store()

    # Check if resolved complaints collection has any data
    if store.count("resolved_complaints") == 0:
        return []

    results = store.search(
        collection  = "resolved_complaints",
        query       = query,
        top_k       = top_k,
        filter_dept = department,
    )

    results = [r for r in results if r["score"] >= COMPLAINT_MIN_SCORE]

    for r in results:
        r["source_label"]    = _label(r["source"])
        r["similarity_pct"]  = f"{round(r['score'] * 100, 1)}%"

    return results


# ─────────────────────────────────────────────────────────────────────────────
#  PUBLIC FUNCTION 3 — Combined retrieval (used by generator in Step 4)
# ─────────────────────────────────────────────────────────────────────────────

def retrieve_combined(
    query      : str,
    department : str,
    policy_k   : int = 3,
    complaint_k: int = 2,
) -> Dict[str, Any]:
    """
    Retrieve from both collections in one call, embedding the query only once.
    Returns a structured context dict ready for the LLM prompt.

    Returns:
        {
            "policy_chunks"    : [...],   # top policy/FAQ results
            "similar_cases"    : [...],   # top resolved complaint results
            "context_text"     : str,     # formatted text block for LLM prompt
            "sources_used"     : [...],   # list of source filenames used
            "has_policy"       : bool,
            "has_similar_cases": bool,
        }
    """
    policy_results   = retrieve_policy(query, department, top_k=policy_k)
    similar_results  = retrieve_similar_complaints(query, department, top_k=complaint_k)

    # Build a single formatted context block for the LLM
    context_parts = []

    if policy_results:
        context_parts.append("=== RELEVANT POLICY / GUIDELINES ===")
        for i, r in enumerate(policy_results, 1):
            context_parts.append(
                f"[{i}] ({r['source_label']}, score={r['score']:.2f})\n{r['text']}"
            )

    if similar_results:
        context_parts.append("\n=== SIMILAR PAST RESOLVED CASES ===")
        for i, r in enumerate(similar_results, 1):
            context_parts.append(
                f"[{i}] (similarity={r['similarity_pct']})\n{r['text']}"
            )

    context_text = "\n\n".join(context_parts) if context_parts else ""

    sources_used = list({r["source"] for r in policy_results + similar_results})

    return {
        "policy_chunks"     : policy_results,
        "similar_cases"     : similar_results,
        "context_text"      : context_text,
        "sources_used"      : sources_used,
        "has_policy"        : len(policy_results) > 0,
        "has_similar_cases" : len(similar_results) > 0,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  UTILITY — Retrieval quality diagnostics
# ─────────────────────────────────────────────────────────────────────────────

def retrieval_diagnostics(query: str, department: str) -> Dict[str, Any]:
    """
    Returns detailed diagnostics for a query — useful for Step 7 evaluation.
    Shows scores across ALL departments (not just the given one) to detect
    cross-department retrieval confusion.
    """
    store = _get_store()

    # Search without department filter to see full score distribution
    all_results = store.search(
        collection = "policy_docs",
        query      = query,
        top_k      = 10,
    )

    # Top result for the correct department
    dept_results = store.search(
        collection  = "policy_docs",
        query       = query,
        top_k       = 3,
        filter_dept = department,
    )

    # Department score breakdown
    dept_scores: Dict[str, float] = {}
    for r in all_results:
        d = r["department"]
        if d not in dept_scores or r["score"] > dept_scores[d]:
            dept_scores[d] = round(r["score"], 4)

    top_dept          = max(dept_scores, key=dept_scores.get) if dept_scores else None
    correct_dept_top  = dept_results[0]["score"] if dept_results else 0.0
    best_overall_top  = all_results[0]["score"]  if all_results  else 0.0

    return {
        "query"              : query,
        "target_department"  : department,
        "top_result_dept"    : top_dept,
        "correct_dept_score" : round(correct_dept_top, 4),
        "best_overall_score" : round(best_overall_top, 4),
        "dept_score_map"     : dept_scores,
        "correct_is_top"     : top_dept == department,
        "dept_results"       : dept_results,
    }
