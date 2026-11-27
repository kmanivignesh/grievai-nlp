"""
Test RAGAS integration with GrievAI evaluation system
"""

import os
import sys

# Add parent dir to path
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _APP_DIR)

print("=" * 70)
print("  RAGAS INTEGRATION TEST")
print("=" * 70)

# Test 1: Check dependencies
print("\n[1/4] Checking dependencies...")
try:
    import ragas
    print(f"  ✓ RAGAS: {ragas.__version__}")
except ImportError as e:
    print(f"  ✗ RAGAS: {e}")
    sys.exit(1)

try:
    import rouge_score
    print(f"  ✓ ROUGE installed")
except ImportError:
    print("  ⚠ ROUGE not installed (optional)")

try:
    import bert_score
    print(f"  ✓ BERTScore installed")
except ImportError:
    print("  ⚠ BERTScore not installed (optional)")

# Test 2: Check evaluation imports
print("\n[2/4] Testing evaluation imports...")
try:
    from rag.generation_evaluator import (
        evaluate_response,
        compute_ragas_metrics,
        EvaluationMetrics
    )
    print("  ✓ Evaluator imports successful")
except ImportError as e:
    print(f"  ✗ Import failed: {e}")
    sys.exit(1)

# Test 3: Run evaluation WITHOUT RAGAS (no API key needed)
print("\n[3/4] Running basic evaluation (no RAGAS)...")
try:
    metrics = evaluate_response(
        complaint_text="My bank account was debited twice for the same transaction",
        department="RBI",
        priority="High",
        use_ragas=False  # Don't use RAGAS for this test
    )
    print(f"  ✓ Evaluation completed")
    print(f"    - Response length: {metrics.response_length} words")
    print(f"    - Faithfulness: {'PASS' if metrics.faithfulness_ok else 'FAIL'}")
    print(f"    - Answer relevancy: {metrics.answer_relevancy:.3f}")
    print(f"    - Context utilization: {metrics.context_utilization:.1%}")
except Exception as e:
    print(f"  ✗ Evaluation failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 4: Check RAGAS availability (requires OpenAI API key)
print("\n[4/4] Checking RAGAS availability...")
from dotenv import load_dotenv
load_dotenv()

openai_key = os.getenv("OPENAI_API_KEY")
gemini_key = os.getenv("GEMINI_API_KEY")

if openai_key:
    print(f"  ✓ OPENAI_API_KEY found (length: {len(openai_key)})")
    print("  → You can use --use-ragas flag for LLM-judge evaluation")
elif gemini_key:
    print(f"  ⚠ OPENAI_API_KEY not found, but GEMINI_API_KEY exists")
    print("  → RAGAS requires OpenAI API key for LLM-judge evaluation")
    print("  → Get free key at: https://platform.openai.com/api-keys")
    print("  → Add to .env: OPENAI_API_KEY=sk-...")
else:
    print("  ✗ No OpenAI API key found")
    print("  → RAGAS LLM-judge metrics will not work without it")
    print("  → Basic metrics (BLEU, ROUGE, BERTScore) work without API key")

print("\n" + "=" * 70)
print("  TEST SUMMARY")
print("=" * 70)
print("  ✓ RAGAS integration successful")
print("  ✓ Basic evaluation metrics working")
if openai_key:
    print("  ✓ RAGAS LLM-judge available (OpenAI API key found)")
else:
    print("  ⚠ RAGAS LLM-judge unavailable (needs OPENAI_API_KEY)")
print("\n  USAGE:")
print("    # Basic evaluation (no API key needed)")
print("    python rag/generation_evaluator.py --complaint \"...\" --dept RBI")
print()
print("    # With RAGAS metrics (requires OPENAI_API_KEY)")
print("    python rag/generation_evaluator.py --complaint \"...\" --dept RBI --use-ragas")
print("=" * 70)
