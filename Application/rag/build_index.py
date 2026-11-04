"""
build_index.py
---------------
Builds (or rebuilds) the vector store from the knowledge base.

Collections created:
  1. policy_docs         — policy.txt + faq.txt + resolution_templates.txt per dept
  2. resolved_complaints — resolved_cases.txt per dept (if exists)

Run from the Application/ directory:
    python rag/build_index.py

Options:
    --rebuild   : Wipe and rebuild both collections from scratch (default: incremental)
    --dept      : Only rebuild a specific department  e.g. --dept RBI
    --collection: Only rebuild 'policy_docs' or 'resolved_complaints'

The script is idempotent — safe to re-run.
"""

import os
import sys
import argparse
import time

# ── Path setup ───────────────────────────────────────────────────────────────
_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _APP_DIR)

from rag.vector_store import VectorStore
from rag.chunker      import chunk_file

# ── Config ───────────────────────────────────────────────────────────────────
KB_DIR = os.path.join(_APP_DIR, "knowledge_base")

DEPARTMENTS = [
    "RailMinIndia",
    "MoHFW_INDIA",
    "RBI",
    "DelhiPolice",
    "dtptraffic",
    "TRAI_Ind",
    "IncomeTaxIndia",
    "MoHUA_India",
]

POLICY_FILES = [
    "policy.txt",
    "faq.txt",
    "resolution_templates.txt",
]

RESOLVED_FILES = [
    "resolved_cases.txt",
]


# ── Helpers ──────────────────────────────────────────────────────────────────

def index_policy_docs(store: VectorStore, departments: list, rebuild: bool):
    """Chunk and embed all policy/FAQ/template files."""
    collection = "policy_docs"

    if rebuild:
        store.clear(collection)

    total_chunks = 0

    for dept in departments:
        dept_dir = os.path.join(KB_DIR, dept)
        if not os.path.isdir(dept_dir):
            print(f"  [WARN] Department directory not found: {dept_dir}")
            continue

        dept_chunks_texts = []
        dept_chunks_metas = []

        for fname in POLICY_FILES:
            fpath = os.path.join(dept_dir, fname)
            if not os.path.isfile(fpath):
                print(f"  [SKIP] {dept}/{fname} not found")
                continue

            chunks = chunk_file(fpath)
            for chunk in chunks:
                dept_chunks_texts.append(chunk["text"])
                dept_chunks_metas.append({
                    "department": dept,
                    "source"    : fname,
                    "chunk_idx" : chunk["chunk_idx"],
                })

        if dept_chunks_texts:
            print(f"\n  [{dept}] Indexing {len(dept_chunks_texts)} chunks from policy files...")
            store.add_batch(collection, dept_chunks_texts, dept_chunks_metas)
            total_chunks += len(dept_chunks_texts)
        else:
            print(f"  [{dept}] No policy chunks found — skipping.")

    return total_chunks


def index_resolved_complaints(store: VectorStore, departments: list, rebuild: bool):
    """Chunk and embed resolved_cases.txt files."""
    collection = "resolved_complaints"

    if rebuild:
        store.clear(collection)

    total_chunks = 0

    for dept in departments:
        dept_dir = os.path.join(KB_DIR, dept)
        for fname in RESOLVED_FILES:
            fpath = os.path.join(dept_dir, fname)
            if not os.path.isfile(fpath):
                continue

            chunks = chunk_file(fpath)
            texts  = [c["text"] for c in chunks]
            metas  = [{
                "department": dept,
                "source"    : fname,
                "chunk_idx" : c["chunk_idx"],
            } for c in chunks]

            if texts:
                print(f"\n  [{dept}] Indexing {len(texts)} resolved complaint chunks...")
                store.add_batch(collection, texts, metas)
                total_chunks += len(texts)

    if total_chunks == 0:
        print("  [INFO] No resolved_cases.txt files found yet.")
        print("         Run knowledge_base/export_resolved_complaints.py after complaints are solved.")

    return total_chunks


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Build GrievAI vector index")
    parser.add_argument("--rebuild",    action="store_true",
                        help="Wipe and rebuild collections from scratch")
    parser.add_argument("--dept",       type=str, default=None,
                        help="Only index a specific department (e.g. RBI)")
    parser.add_argument("--collection", type=str, default=None,
                        choices=["policy_docs", "resolved_complaints"],
                        help="Only rebuild one collection")
    args = parser.parse_args()

    departments = [args.dept] if args.dept else DEPARTMENTS

    print("=" * 60)
    print("  GRIEVAI — VECTOR INDEX BUILDER")
    print("=" * 60)
    print(f"  Mode       : {'REBUILD' if args.rebuild else 'INCREMENTAL'}")
    print(f"  Departments: {departments}")
    print(f"  Collection : {args.collection or 'both'}")
    print("=" * 60)

    store = VectorStore()
    t0    = time.time()

    # ── Index policy docs ─────────────────────────────────────────────────
    if args.collection in (None, "policy_docs"):
        print("\n[1/2] Indexing POLICY DOCUMENTS...")
        n = index_policy_docs(store, departments, rebuild=args.rebuild)
        print(f"      Done — {n} chunks indexed.")

    # ── Index resolved complaints ─────────────────────────────────────────
    if args.collection in (None, "resolved_complaints"):
        print("\n[2/2] Indexing RESOLVED COMPLAINTS...")
        n = index_resolved_complaints(store, departments, rebuild=args.rebuild)
        print(f"      Done — {n} chunks indexed.")

    # ── Summary ───────────────────────────────────────────────────────────
    elapsed = time.time() - t0
    print("\n" + "=" * 60)
    print("  FINAL INDEX STATE")
    info = store.collections_info()
    for cname, count in info.items():
        print(f"  {cname:30s}: {count:5d} documents")
    print(f"  Total time : {elapsed:.1f}s")
    print("=" * 60)


if __name__ == "__main__":
    main()
