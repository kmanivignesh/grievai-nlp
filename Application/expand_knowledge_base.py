"""
expand_knowledge_base.py
-------------------------
Automated knowledge base expansion using official government URLs.

This script scrapes policy documents from the 68+ URLs documented in
POLICY_DATASET_SOURCES.md and ingests them into the vector store.

Usage:
    # Expand all departments
    python expand_knowledge_base.py --all
    
    # Expand specific department
    python expand_knowledge_base.py --dept RBI
    
    # Dry run (show what would be scraped)
    python expand_knowledge_base.py --all --dry-run
"""

import os
import sys
import time
import argparse
from typing import Dict, List

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _APP_DIR)

from rag.web_scraper import ingest_url
from rag.vector_store import VectorStore


# ── Official Government Policy URLs (from POLICY_DATASET_SOURCES.md) ─────────

POLICY_URLS = {
    "RailMinIndia": [
        "https://indianrailways.gov.in",
        "https://contents.irctc.co.in/en/refundRules.html",
        "https://www.indianrailways.gov.in/TDR.html",
        "https://indianrailways.gov.in/Swachh_Rail.html",
        "https://contents.irctc.co.in/en/eticketRules.html",
    ],
    "RBI": [
        "https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=2009",
        "https://rbidocs.rbi.org.in/rdocs/content/pdfs/BANKING_OMBUDSMAN_SCHEME_2006_06012017.pdf",
        "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/NT85E891D8C5A1014645A3B03C246C8A5FB2.PDF",
        "https://www.rbi.org.in/Scripts/bs_viewcontent.aspx?Id=3142",
    ],
    "TRAI_Ind": [
        "https://trai.gov.in/sites/default/files/RegulationUcc19032020.pdf",
        "https://www.trai.gov.in/sites/default/files/DND_Regulation_07_09_2010.pdf",
        "https://trai.gov.in/sites/default/files/MNP_REGULATION_06092009.pdf",
        "https://trai.gov.in/sites/default/files/QoSBroadbandregulations_05102009_0.pdf",
    ],
    "DelhiPolice": [
        "https://delhipolice.gov.in/page/citizen-services",
        "https://delhipolice.gov.in/page/lost-found",
        "https://delhipolice.gov.in/page/senior-citizen-cell",
        "https://delhipolice.gov.in/page/crime-against-women",
    ],
    "dtptraffic": [
        "https://delhitrafficpolice.nic.in/traffic-rules/",
        "https://delhitrafficpolice.nic.in/services/e-challan/",
        "https://delhitrafficpolice.nic.in/road-safety/",
    ],
    "MoHFW_INDIA": [
        "https://www.mohfw.gov.in/Organisation/Departments-of-Health-and-Family-Welfare/Department-of-Health-and-Family-Welfare",
        "https://www.mohfw.gov.in/Major-Programmes",
        "https://mohfw.gov.in/sites/default/files/CLINICAL_ESTABLISHMENTS_ACT_2010.pdf",
    ],
    "IncomeTaxIndia": [
        "https://www.incometaxindia.gov.in/Pages/tax-services/file-income-tax-return.aspx",
        "https://www.incometaxindia.gov.in/Pages/tools/income-tax-calculator.aspx",
        "https://www.incometaxindia.gov.in/Pages/tax-services/taxpayer-services.aspx",
    ],
    "MoHUA_India": [
        "https://mohua.gov.in/cms/schemes-or-programmes.php",
        "https://mohua.gov.in/cms/pmay.php",
        "https://mohua.gov.in/cms/swachh-bharat-mission.php",
    ],
}


def expand_department(dept: str, dry_run: bool = False, store: VectorStore = None):
    """Expand knowledge base for a single department."""
    
    urls = POLICY_URLS.get(dept, [])
    
    if not urls:
        print(f"[WARNING] No URLs defined for department: {dept}")
        return 0
    
    print("\n" + "=" * 70)
    print(f"  EXPANDING: {dept}")
    print("=" * 70)
    print(f"  URLs to scrape: {len(urls)}")
    
    if dry_run:
        print("\n  DRY RUN - Would scrape:")
        for i, url in enumerate(urls, 1):
            print(f"    {i}. {url}")
        return len(urls)
    
    total_chunks = 0
    successful = 0
    failed = 0
    
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] Processing: {url}")
        try:
            chunks = ingest_url(url, dept, store, collection="policy_docs")
            if chunks > 0:
                total_chunks += chunks
                successful += 1
                print(f"  ✓ Success: {chunks} chunks ingested")
            else:
                failed += 1
                print(f"  ⚠ Skipped: No content extracted")
        except Exception as e:
            failed += 1
            print(f"  ✗ Error: {e}")
        
        # Polite delay between requests
        if i < len(urls):
            time.sleep(3)
    
    print("\n" + "-" * 70)
    print(f"  Department Summary: {dept}")
    print(f"    Total chunks   : {total_chunks}")
    print(f"    Successful URLs: {successful}/{len(urls)}")
    print(f"    Failed URLs    : {failed}/{len(urls)}")
    print("-" * 70)
    
    return total_chunks


def main():
    parser = argparse.ArgumentParser(description="Expand GrievAI knowledge base from official sources")
    parser.add_argument("--all", action="store_true", help="Expand all departments")
    parser.add_argument("--dept", type=str, choices=list(POLICY_URLS.keys()), 
                        help="Expand specific department")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be scraped without actually scraping")
    args = parser.parse_args()
    
    if not args.all and not args.dept:
        parser.print_help()
        print("\nERROR: Specify --all or --dept <name>")
        return
    
    print("=" * 70)
    print("  GRIEVAI KNOWLEDGE BASE EXPANSION")
    print("=" * 70)
    
    if args.dry_run:
        print("  MODE: DRY RUN (no actual scraping)")
    else:
        print("  MODE: LIVE SCRAPING")
    
    # Initialize vector store (only if not dry run)
    store = None if args.dry_run else VectorStore()
    
    # Expand departments
    if args.all:
        departments = list(POLICY_URLS.keys())
        print(f"  Departments: {len(departments)}")
    else:
        departments = [args.dept]
        print(f"  Department: {args.dept}")
    
    print("=" * 70)
    
    total_chunks = 0
    for dept in departments:
        chunks = expand_department(dept, dry_run=args.dry_run, store=store)
        total_chunks += chunks
    
    print("\n" + "=" * 70)
    print("  EXPANSION COMPLETE")
    print("=" * 70)
    
    if args.dry_run:
        print(f"  Total URLs to scrape: {total_chunks}")
        print("\n  Run without --dry-run to actually scrape:")
        if args.all:
            print("    python expand_knowledge_base.py --all")
        else:
            print(f"    python expand_knowledge_base.py --dept {args.dept}")
    else:
        print(f"  Total chunks ingested: {total_chunks}")
        print(f"\n  To rebuild the vector index, run:")
        print(f"    python rag/build_index.py")
        print(f"\n  To test retrieval:")
        print(f"    python rag/test_retrieval.py")
    
    print("=" * 70)


if __name__ == "__main__":
    main()
