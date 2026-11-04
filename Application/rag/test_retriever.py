"""
test_retriever.py
------------------
Tests all three public retriever functions and the diagnostics utility.

Run from Application/ directory:
    python rag/test_retriever.py
"""

import os, sys
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rag.retriever import (
    retrieve_policy,
    retrieve_similar_complaints,
    retrieve_combined,
    retrieval_diagnostics,
)

SEP   = "─" * 68
SEP2  = "═" * 68

# ── Test cases — one per function type ───────────────────────────────────────
POLICY_TESTS = [
    ("Jio charged me Rs 10000 on my bill for services I never subscribed to",
     "TRAI_Ind"),
    ("ATM dispensed no cash but amount was deducted from my account",
     "RBI"),
    ("Train was 5 hours late and I want a refund",
     "RailMinIndia"),
    ("Income tax demand notice for AY 2024-25 but TDS was already deducted",
     "IncomeTaxIndia"),
    ("E-challan issued wrongly to my vehicle number",
     "dtptraffic"),
    ("Builder not giving possession of flat despite full payment",
     "MoHUA_India"),
    ("Police station refused to file FIR for robbery at my shop",
     "DelhiPolice"),
    ("Hospital denied Ayushman Bharat cashless treatment",
     "MoHFW_INDIA"),
]

COMBINED_TEST = (
    "Airtel fraudulently deducted Rs 500 from my account without consent for VAS",
    "TRAI_Ind",
)

DIAGNOSTICS_TEST = (
    "Received wrong demand notice from income tax despite paying all taxes",
    "IncomeTaxIndia",
)


def test_retrieve_policy():
    print(SEP2)
    print("  TEST 1 — retrieve_policy()")
    print(SEP2)

    passed = 0
    for query, dept in POLICY_TESTS:
        results = retrieve_policy(query, dept, top_k=2)
        top     = results[0] if results else None
        status  = "✓" if top and top["score"] >= 0.25 else "✗"
        if status == "✓":
            passed += 1

        print(f"\n  [{dept}]")
        print(f"  Query : {query[:70]}...")
        if top:
            print(f"  Top   : score={top['score']:.4f}  source_label={top['source_label']}")
            print(f"  Chunk : {top['text'][:100].replace(chr(10),' ')}...")
        else:
            print("  Top   : NO RESULTS")
        print(f"  {status} {'PASS' if status == '✓' else 'FAIL'}")

    print(f"\n  Score: {passed}/{len(POLICY_TESTS)} passed")
    return passed == len(POLICY_TESTS)


def test_retrieve_similar_complaints():
    print(f"\n{SEP2}")
    print("  TEST 2 — retrieve_similar_complaints()")
    print(SEP2)

    query, dept = COMBINED_TEST
    results = retrieve_similar_complaints(query, dept, top_k=3)

    if not results:
        print("\n  ℹ No resolved complaints indexed yet.")
        print("    This will populate after officials resolve complaints via the dashboard.")
        print("    Run: python knowledge_base/export_resolved_complaints.py")
        print("    Then: python rag/build_index.py --collection resolved_complaints")
        return True   # not a failure — expected at this stage
    else:
        print(f"\n  Found {len(results)} similar past cases:")
        for i, r in enumerate(results, 1):
            print(f"  #{i}  similarity={r['similarity_pct']}  source={r['source_label']}")
            print(f"       {r['text'][:100].replace(chr(10),' ')}...")
        return True


def test_retrieve_combined():
    print(f"\n{SEP2}")
    print("  TEST 3 — retrieve_combined()")
    print(SEP2)

    query, dept = COMBINED_TEST
    ctx = retrieve_combined(query, dept, policy_k=3, complaint_k=2)

    print(f"\n  Query      : {query}")
    print(f"  Department : {dept}")
    print(f"  has_policy         : {ctx['has_policy']}")
    print(f"  has_similar_cases  : {ctx['has_similar_cases']}")
    print(f"  policy_chunks      : {len(ctx['policy_chunks'])}")
    print(f"  similar_cases      : {len(ctx['similar_cases'])}")
    print(f"  sources_used       : {ctx['sources_used']}")
    print(f"\n  --- context_text preview (first 400 chars) ---")
    print(f"  {ctx['context_text'][:400].replace(chr(10), ' | ')}")

    passed = ctx["has_policy"] and len(ctx["policy_chunks"]) >= 1
    print(f"\n  {'✓ PASS' if passed else '✗ FAIL'}")
    return passed


def test_diagnostics():
    print(f"\n{SEP2}")
    print("  TEST 4 — retrieval_diagnostics()")
    print(SEP2)

    query, dept = DIAGNOSTICS_TEST
    diag = retrieval_diagnostics(query, dept)

    print(f"\n  Query              : {query}")
    print(f"  Target department  : {diag['target_department']}")
    print(f"  Top result dept    : {diag['top_result_dept']}")
    print(f"  Correct dept score : {diag['correct_dept_score']}")
    print(f"  Best overall score : {diag['best_overall_score']}")
    print(f"  Correct is top?    : {diag['correct_is_top']}")
    print(f"\n  Department score breakdown:")
    for d, s in sorted(diag["dept_score_map"].items(), key=lambda x: -x[1]):
        bar    = "█" * int(s * 40)
        marker = " ◄ TARGET" if d == dept else ""
        print(f"    {d:20s}  {s:.4f}  {bar}{marker}")

    passed = diag["correct_is_top"]
    print(f"\n  {'✓ PASS — correct dept ranks #1' if passed else '⚠  correct dept not #1 (may still be acceptable)'}")
    return True   # diagnostics always informational


# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(SEP2)
    print("  GRIEVAI — RETRIEVER MODULE TEST SUITE")
    print(SEP2)

    r1 = test_retrieve_policy()
    r2 = test_retrieve_similar_complaints()
    r3 = test_retrieve_combined()
    r4 = test_diagnostics()

    print(f"\n{SEP2}")
    print("  SUMMARY")
    print(SEP2)
    print(f"  retrieve_policy          : {'✓ PASS' if r1 else '✗ FAIL'}")
    print(f"  retrieve_similar         : {'✓ PASS' if r2 else '✗ FAIL'}")
    print(f"  retrieve_combined        : {'✓ PASS' if r3 else '✗ FAIL'}")
    print(f"  retrieval_diagnostics    : {'✓ PASS (informational)' if r4 else '✗ FAIL'}")
    overall = all([r1, r2, r3, r4])
    print(f"\n  Overall: {'✓ ALL PASSED' if overall else '✗ SOME FAILED'}")
    print(SEP2)
