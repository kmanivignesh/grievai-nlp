"""
test_generator.py
------------------
Tests the generation module.

Without API key  → tests template fallback (works offline)
With Gemini key  → tests Gemini 1.5 Flash (put key in Application/.env)

Run from Application/ directory:
    python rag/test_generator.py
"""

import os, sys
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rag.generator import draft_response, _load_env

_load_env()

SEP  = "─" * 68
SEP2 = "═" * 68

TEST_CASES = [
    {
        "complaint" : "Jio has fraudulently charged Rs 50000 on my monthly bill for services I never subscribed to. Complaint raised 45 days ago with zero resolution.",
        "dept"      : "TRAI_Ind",
        "priority"  : "High",
        "citizen"   : "Rahul Sharma",
    },
    {
        "complaint" : "Rs 15000 was fraudulently transferred from my SBI account at an ATM. The bank is refusing accountability.",
        "dept"      : "RBI",
        "priority"  : "High",
        "citizen"   : "Priya Mehta",
    },
    {
        "complaint" : "My train was delayed by 6 hours. IRCTC portal shows no TDR option. I want a full refund.",
        "dept"      : "RailMinIndia",
        "priority"  : "Medium",
        "citizen"   : "Amit Kumar",
    },
    {
        "complaint" : "Wrong income tax demand notice of Rs 200000 for AY 2024-25 despite paying all taxes and submitting TDS.",
        "dept"      : "IncomeTaxIndia",
        "priority"  : "High",
        "citizen"   : "Sunita Patel",
    },
    {
        "complaint" : "E-challan issued to my car for a date it was parked at home. Photo in challan shows a different vehicle.",
        "dept"      : "dtptraffic",
        "priority"  : "Medium",
        "citizen"   : "Vikram Singh",
    },
    {
        "complaint" : "Ayushman Bharat cashless treatment denied at empanelled hospital despite a valid PM-JAY card.",
        "dept"      : "MoHFW_INDIA",
        "priority"  : "High",
        "citizen"   : "Geeta Devi",
    },
    {
        "complaint" : "Police refused to file FIR for theft at my shop saying it is a civil matter.",
        "dept"      : "DelhiPolice",
        "priority"  : "High",
        "citizen"   : "Mohammed Rafi",
    },
    {
        "complaint" : "Builder delayed possession of my flat by 3 years despite full payment. No response to legal notices.",
        "dept"      : "MoHUA_India",
        "priority"  : "High",
        "citizen"   : "Lakshmi Nair",
    },
]


def run():
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key   = os.environ.get("GROQ_API_KEY",   "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY",  "").strip()

    if gemini_key:
        mode = f"Gemini 3.8 Flash    (key: {gemini_key[:8]}...)"
    elif groq_key:
        mode = f"Groq Llama-3.3-70B  (key: {groq_key[:8]}...)"
    elif openai_key:
        mode = f"OpenAI GPT-3.5      (key: {openai_key[:8]}...)"
    else:
        mode = "Template Fallback   (no API key — add GEMINI_API_KEY or GROQ_API_KEY to Application/.env)"

    print(SEP2)
    print("  GRIEVAI — GENERATOR TEST")
    print(f"  Provider: {mode}")
    print(SEP2)

    passed = 0
    for i, tc in enumerate(TEST_CASES, 1):
        print(f"\nTest {i}/8 [{tc['dept']}] priority={tc['priority']}")
        print(f"Complaint : {tc['complaint'][:75]}...")
        print(SEP)

        result = draft_response(
            complaint_text = tc["complaint"],
            department     = tc["dept"],
            priority       = tc["priority"],
            citizen_name   = tc["citizen"],
        )

        print(f"Provider  : {result.provider}  ({result.model_used})")
        print(f"Sources   : {result.sources_used}")
        print(f"Faithful  : {'✓' if result.faithfulness_ok else '⚠'} — {result.faithfulness_note}")
        print(f"\n{'─'*20} DRAFT RESPONSE {'─'*20}")
        print(result.draft_response)
        print(f"{'─'*55}")

        words = len(result.draft_response.split())
        ok    = words >= 40 and len(result.sources_used) > 0
        print(f"{'✓ PASS' if ok else '✗ FAIL'} (words={words})")
        if ok:
            passed += 1

    print(f"\n{SEP2}")
    print(f"  Results : {passed}/8 passed")
    print(f"  Overall : {'✓ ALL PASSED' if passed == 8 else '✗ SOME FAILED'}")
    print(SEP2)

    if not gemini_key and not openai_key:
        print("\n  ── To enable Gemini (free) ──────────────────────────────────")
        print("  1. Get free API key: https://aistudio.google.com/app/apikey")
        print("  2. Open Application/.env")
        print("  3. Replace 'your_gemini_api_key_here' with your key")
        print("  4. Re-run this test")
        print("  ─────────────────────────────────────────────────────────────")


if __name__ == "__main__":
    run()
