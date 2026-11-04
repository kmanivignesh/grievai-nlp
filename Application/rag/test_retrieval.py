"""
test_retrieval.py
------------------
Smoke-tests the vector store retrieval with 8 real-world complaint queries,
one per department. Prints top-3 results with scores.

Run from Application/ directory:
    python rag/test_retrieval.py
"""

import os, sys
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rag.vector_store import VectorStore

TEST_CASES = [
    {
        "query"     : "Train was delayed by 4 hours and I want a refund for my ticket",
        "dept"      : "RailMinIndia",
        "expected"  : "TDR / refund policy",
    },
    {
        "query"     : "Bank charged me for services I never subscribed to on my monthly bill",
        "dept"      : "RBI",
        "expected"  : "hidden charges / KFS policy",
    },
    {
        "query"     : "Mobile operator changed my plan without consent and charged extra",
        "dept"      : "TRAI_Ind",
        "expected"  : "unauthorized plan change regulation",
    },
    {
        "query"     : "Police refused to register my FIR for theft at my house",
        "dept"      : "DelhiPolice",
        "expected"  : "FIR registration right",
    },
    {
        "query"     : "Ambulance took 45 minutes to respond to a cardiac emergency",
        "dept"      : "MoHFW_INDIA",
        "expected"  : "ambulance response time policy",
    },
    {
        "query"     : "Got income tax demand notice but all TDS was deducted by employer",
        "dept"      : "IncomeTaxIndia",
        "expected"  : "TDS credit / rectification Section 154",
    },
    {
        "query"     : "E-challan issued to my vehicle for a date when it was parked at home",
        "dept"      : "dtptraffic",
        "expected"  : "contesting wrong e-challan",
    },
    {
        "query"     : "Builder delayed possession of my flat by 2 years under RERA",
        "dept"      : "MoHUA_India",
        "expected"  : "RERA builder delay compensation",
    },
]

SEPARATOR = "─" * 70

def run_tests():
    store = VectorStore()

    print("=" * 70)
    print("  GRIEVAI RETRIEVAL SMOKE TEST")
    print("=" * 70)

    all_pass = True
    for i, tc in enumerate(TEST_CASES, 1):
        print(f"\nTest {i}: [{tc['dept']}]")
        print(f"Query   : {tc['query']}")
        print(f"Expected: {tc['expected']}")
        print(SEPARATOR)

        results = store.search(
            collection  = "policy_docs",
            query       = tc["query"],
            top_k       = 3,
            filter_dept = tc["dept"],
        )

        if not results:
            print("  ✗ NO RESULTS RETURNED")
            all_pass = False
            continue

        top_score = results[0]["score"]
        for j, r in enumerate(results, 1):
            preview = r["text"][:120].replace("\n", " ") + "..."
            print(f"  #{j}  score={r['score']:.4f}  source={r['source']}")
            print(f"      {preview}")

        # Pass threshold: top result must have cosine sim >= 0.25
        status = "✓ PASS" if top_score >= 0.25 else "⚠ LOW SCORE"
        if top_score < 0.25:
            all_pass = False
        print(f"\n  Result: {status} (top score: {top_score:.4f})")

    print("\n" + "=" * 70)
    print(f"  Overall: {'✓ ALL TESTS PASSED' if all_pass else '⚠ SOME TESTS BELOW THRESHOLD'}")
    print("=" * 70)

if __name__ == "__main__":
    run_tests()
