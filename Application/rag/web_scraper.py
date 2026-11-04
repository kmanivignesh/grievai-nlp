"""
web_scraper.py
--------------
Automated web scraping + PDF extraction for knowledge base expansion.

Features:
  1. Google search for official government policy documents
  2. PDF extraction (PyMuPDF / pdfplumber)
  3. Web page text extraction (BeautifulSoup)
  4. Automatic chunking and ingestion into vector store

Usage:
    python rag/web_scraper.py --dept RBI --topic "ATM fraud refund policy"
"""

import os
import sys
import re
import requests
import time
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _APP_DIR)

from rag.chunker import chunk_text
from rag.vector_store import VectorStore


# ── Department official domains (for filtering) ──────────────────────────────
DEPT_DOMAINS = {
    "RailMinIndia": ["indianrailways.gov.in", "irctc.co.in"],
    "RBI": ["rbi.org.in"],
    "TRAI_Ind": ["trai.gov.in"],
    "DelhiPolice": ["delhipolice.gov.in"],
    "dtptraffic": ["delhitrafficpolice.nic.in"],
    "MoHFW_INDIA": ["mohfw.gov.in"],
    "IncomeTaxIndia": ["incometaxindia.gov.in"],
    "MoHUA_India": ["mohua.gov.in"],
}


# ── Web scraping ─────────────────────────────────────────────────────────────

def search_google(query: str, dept: str, max_results: int = 5) -> List[str]:
    """
    Search Google for query + restrict to official department domains.
    Returns list of URLs.
    
    NOTE: For production, use Google Custom Search API (100 free queries/day)
          or SerpAPI. This is a placeholder for the structure.
    """
    print(f"\n[WebScraper] Searching Google: '{query}' (dept={dept})")
    
    # Filter by department domains
    domains = DEPT_DOMAINS.get(dept, [])
    site_query = " OR ".join([f"site:{d}" for d in domains]) if domains else ""
    
    full_query = f"{query} {site_query} filetype:pdf OR policy OR guidelines"
    
    print(f"[WebScraper] Query constructed: {full_query}")
    print(f"[WebScraper] NOTE: Google Custom Search API integration needed for live scraping.")
    print(f"[WebScraper] For now, manually provide URLs or integrate SerpAPI/ScraperAPI.")
    
    # Placeholder — in production, replace with actual API call:
    # from googleapiclient.discovery import build
    # service = build("customsearch", "v1", developerKey=API_KEY)
    # result = service.cse().list(q=full_query, cx=CSE_ID, num=max_results).execute()
    # return [item['link'] for item in result.get('items', [])]
    
    return []  # Return empty for now — user provides URLs manually


def extract_pdf(url: str) -> Optional[str]:
    """
    Download PDF from URL and extract text using PyMuPDF (fitz).
    Falls back to pdfplumber if PyMuPDF fails.
    """
    try:
        print(f"[WebScraper] Downloading PDF: {url}")
        response = requests.get(url, timeout=30, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        response.raise_for_status()
        
        pdf_bytes = response.content
        
        # Try PyMuPDF first (faster)
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()
            text = "\n\n".join(text_parts)
            print(f"[WebScraper] Extracted {len(text)} chars using PyMuPDF")
            return text
        except ImportError:
            print("[WebScraper] PyMuPDF not installed, trying pdfplumber...")
        
        # Fallback to pdfplumber
        try:
            import pdfplumber
            import io
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                text_parts = [page.extract_text() for page in pdf.pages if page.extract_text()]
            text = "\n\n".join(text_parts)
            print(f"[WebScraper] Extracted {len(text)} chars using pdfplumber")
            return text
        except ImportError:
            print("[WebScraper] ERROR: Neither PyMuPDF nor pdfplumber installed.")
            print("              Install with: pip install PyMuPDF pdfplumber")
            return None
        
    except Exception as e:
        print(f"[WebScraper] PDF extraction failed: {e}")
        return None


def extract_webpage(url: str) -> Optional[str]:
    """
    Extract main text content from a webpage using BeautifulSoup.
    """
    try:
        from bs4 import BeautifulSoup
        
        print(f"[WebScraper] Fetching webpage: {url}")
        response = requests.get(url, timeout=20, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Remove script/style tags
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        
        # Extract text from main content tags
        main_content = soup.find("main") or soup.find("article") or soup.find("div", class_=re.compile("content|main"))
        
        if main_content:
            text = main_content.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)
        
        # Clean up whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        print(f"[WebScraper] Extracted {len(text)} chars from webpage")
        return text
        
    except ImportError:
        print("[WebScraper] ERROR: BeautifulSoup not installed.")
        print("              Install with: pip install beautifulsoup4 lxml")
        return None
    except Exception as e:
        print(f"[WebScraper] Webpage extraction failed: {e}")
        return None


def ingest_url(url: str, department: str, store: VectorStore, collection: str = "policy_docs"):
    """
    Download content from URL, chunk it, and add to vector store.
    """
    # Detect if PDF or webpage
    if url.lower().endswith(".pdf"):
        text = extract_pdf(url)
        source_type = "PDF"
    else:
        text = extract_webpage(url)
        source_type = "Webpage"
    
    if not text or len(text) < 100:
        print(f"[WebScraper] Skipping {url} — insufficient content extracted")
        return 0
    
    # Generate source name from URL
    parsed = urlparse(url)
    source_name = f"{parsed.netloc}_{parsed.path.split('/')[-1][:30]}"
    source_name = re.sub(r'[^\w\-_.]', '_', source_name)
    
    # Chunk the text
    chunks = chunk_text(text, source=f"{source_type}:{source_name}")
    
    if not chunks:
        print(f"[WebScraper] No chunks generated from {url}")
        return 0
    
    # Add to vector store
    texts = [c["text"] for c in chunks]
    metas = [{
        "department": department,
        "source": f"{source_type}:{source_name}",
        "url": url,
        "chunk_idx": c["chunk_idx"],
    } for c in chunks]
    
    store.add_batch(collection, texts, metas)
    print(f"[WebScraper] ✓ Ingested {len(chunks)} chunks from {url}")
    return len(chunks)


# ── Main CLI ─────────────────────────────────────────────────────────────────

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Scrape web content and ingest into GrievAI")
    parser.add_argument("--dept", required=True, choices=list(DEPT_DOMAINS.keys()),
                        help="Department name")
    parser.add_argument("--urls", nargs="+", help="List of URLs to scrape (PDFs or webpages)")
    parser.add_argument("--topic", type=str, help="Google search topic (not implemented yet)")
    parser.add_argument("--collection", default="policy_docs", 
                        choices=["policy_docs", "resolved_complaints"],
                        help="Target collection")
    args = parser.parse_args()
    
    if not args.urls:
        print("ERROR: --urls required. Provide URLs to scrape.")
        print("\nExample:")
        print('  python rag/web_scraper.py --dept RBI --urls "https://rbi.org.in/fraud-policy.pdf"')
        return
    
    store = VectorStore()
    total_chunks = 0
    
    print("=" * 70)
    print("  GRIEVAI WEB SCRAPER")
    print("=" * 70)
    print(f"  Department : {args.dept}")
    print(f"  Collection : {args.collection}")
    print(f"  URLs       : {len(args.urls)}")
    print("=" * 70)
    
    for url in args.urls:
        chunks = ingest_url(url, args.dept, store, args.collection)
        total_chunks += chunks
        time.sleep(2)  # Polite delay between requests
    
    print("\n" + "=" * 70)
    print(f"  SUCCESS — Ingested {total_chunks} new chunks")
    print("=" * 70)
    print(f"\n  To test retrieval, run:")
    print(f'    python rag/test_retrieval.py')


if __name__ == "__main__":
    main()
