"""
generation_evaluator.py
------------------------
Automated evaluation of RAG generation quality using multiple metrics.

Metrics implemented:
  1. BLEU Score         — n-gram overlap with reference (if available)
  2. ROUGE-L Score      — Longest common subsequence with reference
  3. BERTScore          — Semantic similarity using embeddings
  4. Answer Relevancy   — Query-response semantic similarity
  5. Faithfulness       — Hallucination detection (already implemented)
  6. Context Utilization— % of retrieved chunks cited in response
  7. Response Length    — Word count compliance (150-200 words)

Usage:
    # Evaluate a single response
    python rag/generation_evaluator.py --complaint "Train delayed 4 hours" --dept RailMinIndia
    
    # Batch evaluate test set
    python rag/generation_evaluator.py --test-file test_cases.json --output results.csv
"""

import os
import sys
import re
import json
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _APP_DIR)

from rag.generator import draft_response
from rag.retriever import retrieve_combined


# ── Evaluation result dataclass ──────────────────────────────────────────────

@dataclass
class EvaluationMetrics:
    # Input
    complaint_text: str
    department: str
    priority: str
    
    # Generated response
    response: str
    provider: str
    
    # Retrieval metrics
    num_policy_chunks: int
    num_similar_cases: int
    
    # Generation quality metrics
    faithfulness_ok: bool
    faithfulness_note: str
    response_length: int
    length_compliant: bool  # 150-200 words
    
    # Semantic metrics (require libraries)
    answer_relevancy: Optional[float] = None    # 0-1
    bertscore_f1: Optional[float] = None        # 0-1
    context_utilization: Optional[float] = None # 0-1
    
    # Reference-based metrics (if reference available)
    bleu_score: Optional[float] = None          # 0-1
    rouge_l_score: Optional[float] = None       # 0-1
    
    # Human evaluation placeholder
    human_rating: Optional[int] = None          # 1-5


# ── Metric calculators ───────────────────────────────────────────────────────

def compute_answer_relevancy(query: str, response: str) -> float:
    """
    Measure semantic similarity between query and response.
    High score means response is on-topic.
    """
    try:
        from sentence_transformers import SentenceTransformer, util
        from rag.vector_store import _get_model
        
        model = _get_model()  # Reuse cached all-MiniLM-L6-v2
        
        query_emb = model.encode(query, convert_to_numpy=True)
        resp_emb = model.encode(response, convert_to_numpy=True)
        
        similarity = float(util.cos_sim(query_emb, resp_emb)[0][0])
        return max(0.0, min(1.0, similarity))
    except Exception as e:
        print(f"[Evaluator] Answer relevancy calculation failed: {e}")
        return None


def compute_context_utilization(response: str, context_chunks: List[Dict]) -> float:
    """
    Estimate how much of the retrieved context was actually used in the response.
    Uses fuzzy matching of key phrases.
    """
    if not context_chunks:
        return 0.0
    
    response_lower = response.lower()
    used_chunks = 0
    
    for chunk in context_chunks:
        chunk_text = chunk.get("text", "").lower()
        
        # Extract key phrases (4+ word sequences)
        phrases = re.findall(r'\b\w+(?:\s+\w+){3,}\b', chunk_text)
        
        # Check if any phrase appears in response
        for phrase in phrases[:5]:  # Check top 5 phrases per chunk
            if phrase in response_lower:
                used_chunks += 1
                break
    
    return used_chunks / len(context_chunks)


def compute_bertscore(response: str, reference: str) -> Optional[float]:
    """
    BERTScore F1 — semantic similarity between response and reference.
    Requires bert-score library.
    """
    try:
        from bert_score import score
        
        P, R, F1 = score([response], [reference], lang="en", model_type="distilbert-base-uncased")
        return float(F1[0])
    except ImportError:
        print("[Evaluator] BERTScore requires 'bert-score' library.")
        print("            Install with: pip install bert-score")
        return None
    except Exception as e:
        print(f"[Evaluator] BERTScore calculation failed: {e}")
        return None


def compute_bleu(response: str, reference: str) -> Optional[float]:
    """
    BLEU score — n-gram overlap with reference response.
    """
    try:
        from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
        import nltk
        
        # Download required NLTK data (one-time)
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt', quiet=True)
        
        reference_tokens = reference.lower().split()
        response_tokens = response.lower().split()
        
        smoothing = SmoothingFunction().method1
        score = sentence_bleu([reference_tokens], response_tokens, 
                              smoothing_function=smoothing)
        return float(score)
    except ImportError:
        print("[Evaluator] BLEU requires 'nltk' library.")
        return None
    except Exception as e:
        print(f"[Evaluator] BLEU calculation failed: {e}")
        return None


def compute_rouge(response: str, reference: str) -> Optional[float]:
    """
    ROUGE-L score — longest common subsequence F1.
    """
    try:
        from rouge_score import rouge_scorer
        
        scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)
        scores = scorer.score(reference, response)
        return float(scores['rougeL'].fmeasure)
    except ImportError:
        print("[Evaluator] ROUGE requires 'rouge-score' library.")
        print("            Install with: pip install rouge-score")
        return None
    except Exception as e:
        print(f"[Evaluator] ROUGE calculation failed: {e}")
        return None


# ── Main evaluator ───────────────────────────────────────────────────────────

def evaluate_response(
    complaint_text: str,
    department: str,
    priority: str = "Medium",
    reference_response: Optional[str] = None,
) -> EvaluationMetrics:
    """
    Generate a response using the RAG pipeline and evaluate it.
    """
    # Generate response
    result = draft_response(
        complaint_text=complaint_text,
        department=department,
        priority=priority,
        citizen_name="Citizen",
        fast_mode=False,
    )
    
    response = result.draft_response
    response_words = response.split()
    
    # Basic metrics
    metrics = EvaluationMetrics(
        complaint_text=complaint_text,
        department=department,
        priority=priority,
        response=response,
        provider=result.provider,
        num_policy_chunks=len(result.policy_chunks),
        num_similar_cases=len(result.similar_cases),
        faithfulness_ok=result.faithfulness_ok,
        faithfulness_note=result.faithfulness_note,
        response_length=len(response_words),
        length_compliant=(150 <= len(response_words) <= 200),
    )
    
    # Answer relevancy (always compute)
    metrics.answer_relevancy = compute_answer_relevancy(complaint_text, response)
    
    # Context utilization
    all_chunks = result.policy_chunks + result.similar_cases
    metrics.context_utilization = compute_context_utilization(response, all_chunks)
    
    # Reference-based metrics (only if reference provided)
    if reference_response:
        metrics.bleu_score = compute_bleu(response, reference_response)
        metrics.rouge_l_score = compute_rouge(response, reference_response)
        metrics.bertscore_f1 = compute_bertscore(response, reference_response)
    
    return metrics


# ── Batch evaluation ─────────────────────────────────────────────────────────

def evaluate_test_set(test_file: str, output_file: str):
    """
    Evaluate multiple test cases from a JSON file.
    
    Expected JSON format:
    [
        {
            "complaint_text": "...",
            "department": "RBI",
            "priority": "High",
            "reference_response": "..."  // optional
        },
        ...
    ]
    """
    with open(test_file, "r", encoding="utf-8") as f:
        test_cases = json.load(f)
    
    print(f"[Evaluator] Loaded {len(test_cases)} test cases from {test_file}")
    
    results = []
    for i, case in enumerate(test_cases, 1):
        print(f"\n[Evaluator] Evaluating case {i}/{len(test_cases)}...")
        
        metrics = evaluate_response(
            complaint_text=case["complaint_text"],
            department=case["department"],
            priority=case.get("priority", "Medium"),
            reference_response=case.get("reference_response"),
        )
        
        results.append(asdict(metrics))
    
    # Save results as CSV
    import csv
    
    with open(output_file, "w", encoding="utf-8", newline="") as f:
        if results:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
    
    print(f"\n[Evaluator] Results saved to {output_file}")
    
    # Print summary statistics
    print("\n" + "=" * 70)
    print("  EVALUATION SUMMARY")
    print("=" * 70)
    
    faithful_count = sum(1 for r in results if r["faithfulness_ok"])
    length_compliant = sum(1 for r in results if r["length_compliant"])
    
    print(f"  Total cases       : {len(results)}")
    print(f"  Faithful responses: {faithful_count}/{len(results)} ({faithful_count/len(results)*100:.1f}%)")
    print(f"  Length compliant  : {length_compliant}/{len(results)} ({length_compliant/len(results)*100:.1f}%)")
    
    if any(r["answer_relevancy"] for r in results):
        avg_relevancy = sum(r["answer_relevancy"] or 0 for r in results) / len(results)
        print(f"  Avg answer relevancy: {avg_relevancy:.3f}")
    
    if any(r["context_utilization"] for r in results):
        avg_util = sum(r["context_utilization"] or 0 for r in results) / len(results)
        print(f"  Avg context usage   : {avg_util:.3f}")
    
    if any(r["bleu_score"] for r in results):
        avg_bleu = sum(r["bleu_score"] or 0 for r in results) / len([r for r in results if r["bleu_score"]])
        print(f"  Avg BLEU score      : {avg_bleu:.3f}")
    
    if any(r["rouge_l_score"] for r in results):
        avg_rouge = sum(r["rouge_l_score"] or 0 for r in results) / len([r for r in results if r["rouge_l_score"]])
        print(f"  Avg ROUGE-L score   : {avg_rouge:.3f}")
    
    print("=" * 70)


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Evaluate GrievAI generation quality")
    parser.add_argument("--complaint", type=str, help="Single complaint to evaluate")
    parser.add_argument("--dept", type=str, help="Department (required if --complaint used)")
    parser.add_argument("--priority", type=str, default="Medium", choices=["Low", "Medium", "High"])
    parser.add_argument("--test-file", type=str, help="JSON file with test cases")
    parser.add_argument("--output", type=str, default="evaluation_results.csv", 
                        help="Output CSV file for batch evaluation")
    args = parser.parse_args()
    
    if args.test_file:
        # Batch evaluation
        evaluate_test_set(args.test_file, args.output)
    
    elif args.complaint and args.dept:
        # Single evaluation
        print("=" * 70)
        print("  SINGLE COMPLAINT EVALUATION")
        print("=" * 70)
        
        metrics = evaluate_response(args.complaint, args.dept, args.priority)
        
        print("\n" + "=" * 70)
        print("  RESULTS")
        print("=" * 70)
        print(f"  Provider          : {metrics.provider}")
        print(f"  Response length   : {metrics.response_length} words {'✓' if metrics.length_compliant else '⚠'}")
        print(f"  Faithfulness      : {'✓ PASS' if metrics.faithfulness_ok else '⚠ FAIL'}")
        print(f"                      {metrics.faithfulness_note}")
        print(f"  Answer relevancy  : {metrics.answer_relevancy:.3f}" if metrics.answer_relevancy else "  (not computed)")
        print(f"  Context used      : {metrics.context_utilization:.1%}" if metrics.context_utilization else "  (not computed)")
        print(f"  Policy chunks     : {metrics.num_policy_chunks}")
        print(f"  Similar cases     : {metrics.num_similar_cases}")
        print("=" * 70)
        print("\nGENERATED RESPONSE:")
        print("-" * 70)
        print(metrics.response)
        print("=" * 70)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
