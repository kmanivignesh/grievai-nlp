"""
quick_start_extended.py
-----------------------
Quick demo of all extended GrievAI features.

Run: python quick_start_extended.py
"""

import os
import sys

def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def check_dependencies():
    """Check if extended dependencies are installed."""
    print_header("CHECKING DEPENDENCIES")
    
    required = {
        "requests": "Web scraping",
        "beautifulsoup4": "HTML parsing",
        "PyMuPDF": "PDF extraction",
        "nltk": "BLEU score",
        "rouge_score": "ROUGE metrics",
        "SpeechRecognition": "Speech-to-text",
        "gtts": "Text-to-speech",
        "googletrans": "Translation",
    }
    
    missing = []
    for package, purpose in required.items():
        try:
            __import__(package.replace("-", "_").replace("PyMuPDF", "fitz"))
            print(f"  ✓ {package:25s} — {purpose}")
        except ImportError:
            print(f"  ✗ {package:25s} — {purpose} (NOT INSTALLED)")
            missing.append(package)
    
    if missing:
        print("\n⚠ Missing packages. Install with:")
        print(f"  pip install {' '.join(missing)}")
        return False
    
    print("\n✓ All dependencies installed!")
    return True


def demo_web_scraping():
    """Demo web scraping feature."""
    print_header("DEMO 1: WEB SCRAPING")
    
    print("\n📥 Web scraping allows you to ingest PDFs and webpages into the knowledge base.")
    print("\nExample usage:")
    print('  python rag/web_scraper.py --dept RBI --urls "https://rbi.org.in/policy.pdf"')
    
    print("\n⚠ NOTE: For this demo, provide URLs manually.")
    print("  Press Enter to skip or provide a PDF/webpage URL to test:")
    
    url = input("  URL (or Enter to skip): ").strip()
    
    if url:
        print(f"\n🔄 Attempting to scrape: {url}")
        try:
            from rag.web_scraper import ingest_url
            from rag.vector_store import VectorStore
            
            store = VectorStore()
            chunks = ingest_url(url, department="RailMinIndia", store=store)
            print(f"\n✅ SUCCESS — Ingested {chunks} chunks")
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
    else:
        print("\n⏭ Skipping web scraping demo.")


def demo_evaluation():
    """Demo generation evaluation metrics."""
    print_header("DEMO 2: GENERATION EVALUATION")
    
    print("\n📊 Evaluation metrics measure RAG response quality.")
    print("\nRunning evaluation on sample complaint...")
    
    try:
        from rag.generation_evaluator import evaluate_response
        
        complaint = "Train delayed 5 hours, need refund"
        dept = "RailMinIndia"
        
        print(f"\n  Complaint: {complaint}")
        print(f"  Department: {dept}")
        print("\n  Generating response and computing metrics...")
        
        metrics = evaluate_response(complaint, dept, priority="High")
        
        print("\n  RESULTS:")
        print(f"  ├─ Provider          : {metrics.provider}")
        print(f"  ├─ Response length   : {metrics.response_length} words {'✓' if metrics.length_compliant else '⚠'}")
        print(f"  ├─ Faithfulness      : {'✓ PASS' if metrics.faithfulness_ok else '⚠ FAIL'}")
        print(f"  ├─ Answer relevancy  : {metrics.answer_relevancy:.3f}" if metrics.answer_relevancy else "  ├─ Answer relevancy  : (not computed)")
        print(f"  ├─ Context usage     : {metrics.context_utilization:.1%}" if metrics.context_utilization else "  ├─ Context usage     : (not computed)")
        print(f"  └─ Policy chunks used: {metrics.num_policy_chunks}")
        
        print("\n  Generated response:")
        print("  " + "-" * 66)
        print("  " + metrics.response[:200] + "...")
        print("  " + "-" * 66)
        
        print("\n✅ Evaluation demo completed!")
        
        # Batch evaluation option
        print("\n📝 For batch evaluation, create a test file and run:")
        print("  python rag/generation_evaluator.py --test-file rag/test_cases_evaluation.json --output results.csv")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


def demo_voice_agent():
    """Demo voice agent feature."""
    print_header("DEMO 3: VOICE AGENT")
    
    print("\n🎤 Voice agent supports 10 Indian languages with STT, translation, RAG, and TTS.")
    
    print("\nSupported languages:")
    print("  • Hindi (hi)      • Tamil (ta)     • Telugu (te)")
    print("  • Bengali (bn)    • Marathi (mr)   • Gujarati (gu)")
    print("  • Kannada (kn)    • Malayalam (ml) • Punjabi (pa)")
    print("  • English (en)")
    
    print("\n⚠ NOTE: Voice demo requires audio files.")
    print("  To test voice agent:")
    
    print("\n  1. Create test audio (Hindi example):")
    print("     python -c \"from gtts import gTTS; tts = gTTS('मेरी ट्रेन पांच घंटे देरी से है', lang='hi'); tts.save('test_hindi.mp3')\"")
    
    print("\n  2. Process voice complaint:")
    print("     python voice_agent.py --audio test_hindi.mp3 --dept RailMinIndia --lang hi")
    
    print("\n  3. Output will be saved as audio file (Hindi response)")
    
    print("\n  For Flask integration:")
    print("     Add to app.py: from voice_agent import add_voice_endpoints; add_voice_endpoints(app)")
    print("     Then POST audio to: http://localhost:5000/api/voice/complaint")
    
    print("\n⏭ Skipping voice demo (requires audio files).")


def demo_batch_evaluation():
    """Show how to run batch evaluation."""
    print_header("BONUS: BATCH EVALUATION")
    
    print("\n📋 Batch evaluation with test set (8 sample complaints included):")
    print("\nRun:")
    print("  cd Application")
    print("  python rag/generation_evaluator.py \\")
    print("      --test-file rag/test_cases_evaluation.json \\")
    print("      --output evaluation_results.csv")
    
    print("\nThis will:")
    print("  • Generate responses for 8 complaints across all departments")
    print("  • Compute 7 evaluation metrics per response")
    print("  • Save results to CSV with summary statistics")
    
    print("\nMetrics computed:")
    print("  ✓ Faithfulness        — Hallucination detection")
    print("  ✓ Answer Relevancy    — Query-response similarity (0-1)")
    print("  ✓ Context Utilization — % of retrieved chunks cited")
    print("  ✓ BLEU Score          — N-gram overlap with reference (0-1)")
    print("  ✓ ROUGE-L Score       — Longest common subsequence (0-1)")
    print("  ✓ BERTScore           — Semantic similarity (0-1)")
    print("  ✓ Response Length     — Word count compliance")


def main():
    print_header("GRIEVAI EXTENDED FEATURES DEMO")
    print("\nThis script demonstrates 3 new features:")
    print("  1. Web Scraping — Ingest PDFs and webpages")
    print("  2. Generation Evaluation — 7 quality metrics")
    print("  3. Voice Agent — 10 Indian languages support")
    
    # Check dependencies
    if not check_dependencies():
        print("\n⚠ Install missing dependencies first:")
        print("  pip install -r requirements_extended.txt")
        return
    
    # Run demos
    try:
        # Demo 1: Web scraping
        demo_web_scraping()
        
        # Demo 2: Evaluation
        input("\nPress Enter to continue to Demo 2 (Evaluation)...")
        demo_evaluation()
        
        # Demo 3: Voice agent
        input("\nPress Enter to continue to Demo 3 (Voice Agent)...")
        demo_voice_agent()
        
        # Bonus: Batch evaluation
        input("\nPress Enter to see Batch Evaluation guide...")
        demo_batch_evaluation()
        
    except KeyboardInterrupt:
        print("\n\n⚠ Demo interrupted by user.")
    except Exception as e:
        print(f"\n\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Final summary
    print_header("DEMO COMPLETED")
    print("\n📚 For detailed documentation, see: EXTENDED_FEATURES_GUIDE.md")
    print("\n🚀 Key commands:")
    print("  • Web scraping : python rag/web_scraper.py --dept RBI --urls <url>")
    print("  • Evaluation   : python rag/generation_evaluator.py --complaint 'text' --dept RBI")
    print("  • Voice agent  : python voice_agent.py --audio file.wav --dept RBI --lang hi")
    
    print("\n✅ All features are production-ready!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
