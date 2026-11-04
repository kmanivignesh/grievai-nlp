"""
vector_store.py
----------------
Lightweight vector store backed by numpy arrays + JSON metadata.
No external database required — works entirely with sentence-transformers and numpy.

Two collections are maintained:
  - policy_docs       : chunked policy/FAQ/template text per department
  - resolved_complaints : past solved complaint texts per department

Each collection is stored as:
  vector_store/<collection>/embeddings.npy   — float32 array (N, 384)
  vector_store/<collection>/metadata.json    — list of N metadata dicts

Usage:
    store = VectorStore()
    store.add(collection="policy_docs", text="...", metadata={"dept": "RBI", "source": "policy.txt"})
    results = store.search(collection="policy_docs", query="ATM fraud refund", top_k=3)
"""

import os
import json
import numpy as np
from typing import List, Dict, Any, Optional

# ── Path setup ──────────────────────────────────────────────────────────────
_THIS_DIR   = os.path.dirname(os.path.abspath(__file__))
_STORE_DIR  = os.path.join(_THIS_DIR, "vector_store")
os.makedirs(_STORE_DIR, exist_ok=True)

# ── Lazy-load the embedding model (singleton) ────────────────────────────────
_EMBED_MODEL = None

# Use the local HuggingFace cache snapshot — no internet required
_HF_CACHE_SNAPSHOT = os.path.expanduser(
    "~/.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2"
    "/snapshots/1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
)
_MODEL_NAME = _HF_CACHE_SNAPSHOT if os.path.isdir(_HF_CACHE_SNAPSHOT) else "all-MiniLM-L6-v2"


def _get_model():
    global _EMBED_MODEL
    if _EMBED_MODEL is None:
        # Force fully offline — no HuggingFace network calls
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_DATASETS_OFFLINE"]  = "1"
        from sentence_transformers import SentenceTransformer
        print(f"[VectorStore] Loading embedding model from local cache...")
        _EMBED_MODEL = SentenceTransformer(_MODEL_NAME, local_files_only=True)
        print("[VectorStore] Model loaded.")
    return _EMBED_MODEL


# ── Paths for a collection ────────────────────────────────────────────────────
def _emb_path(collection: str) -> str:
    return os.path.join(_STORE_DIR, f"{collection}_embeddings.npy")

def _meta_path(collection: str) -> str:
    return os.path.join(_STORE_DIR, f"{collection}_metadata.json")


# ── Core VectorStore class ────────────────────────────────────────────────────
class VectorStore:
    """
    Persistent vector store using numpy + JSON.
    Thread-safe for read; writes should be done via build_index.py only.
    """

    def __init__(self):
        # In-memory cache: {collection: (embeddings_array, metadata_list)}
        self._cache: Dict[str, tuple] = {}

    # ── Private helpers ───────────────────────────────────────────────────────

    def _load(self, collection: str):
        """Load collection from disk into memory cache."""
        ep = _emb_path(collection)
        mp = _meta_path(collection)
        if os.path.isfile(ep) and os.path.isfile(mp):
            embeddings = np.load(ep)          # shape (N, 384)
            with open(mp, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            self._cache[collection] = (embeddings, metadata)
        else:
            # Empty collection
            self._cache[collection] = (np.empty((0, 384), dtype=np.float32), [])

    def _get(self, collection: str):
        if collection not in self._cache:
            self._load(collection)
        return self._cache[collection]

    def _save(self, collection: str):
        """Persist in-memory cache to disk."""
        embeddings, metadata = self._cache[collection]
        np.save(_emb_path(collection), embeddings)
        with open(_meta_path(collection), "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _cosine_similarity(query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
        """
        Compute cosine similarity between a single query vector and all rows in matrix.
        Returns array of shape (N,).
        """
        # Normalise query
        q_norm = query_vec / (np.linalg.norm(query_vec) + 1e-10)
        # Normalise each row
        norms = np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-10
        m_norm = matrix / norms
        return (m_norm @ q_norm).astype(np.float32)

    # ── Public API ────────────────────────────────────────────────────────────

    def count(self, collection: str) -> int:
        """Return number of documents in a collection."""
        embeddings, _ = self._get(collection)
        return len(embeddings)

    def add(self, collection: str, text: str, metadata: Dict[str, Any]):
        """
        Embed `text` and add it to `collection` with associated `metadata`.
        Persists to disk immediately.
        """
        model = _get_model()
        vec = model.encode(text, convert_to_numpy=True).astype(np.float32)   # (384,)
        vec = vec.reshape(1, -1)

        embeddings, metas = self._get(collection)

        if embeddings.shape[0] == 0:
            new_embeddings = vec
        else:
            new_embeddings = np.vstack([embeddings, vec])

        meta_entry = {"text": text, **metadata}
        new_metas  = metas + [meta_entry]

        self._cache[collection] = (new_embeddings, new_metas)
        self._save(collection)

    def add_batch(self, collection: str, texts: List[str], metadatas: List[Dict[str, Any]]):
        """
        Batch-embed a list of texts and add them all at once. Much faster than
        calling add() in a loop because sentence-transformers batches GPU calls.
        """
        assert len(texts) == len(metadatas), "texts and metadatas must have equal length"
        if not texts:
            return

        model = _get_model()
        print(f"[VectorStore] Embedding {len(texts)} chunks for '{collection}'...")
        vecs = model.encode(texts, convert_to_numpy=True,
                            batch_size=64, show_progress_bar=True).astype(np.float32)

        embeddings, metas = self._get(collection)

        if embeddings.shape[0] == 0:
            new_embeddings = vecs
        else:
            new_embeddings = np.vstack([embeddings, vecs])

        new_metas = metas + [{"text": t, **m} for t, m in zip(texts, metadatas)]

        self._cache[collection] = (new_embeddings, new_metas)
        self._save(collection)
        print(f"[VectorStore] '{collection}' now has {len(new_metas)} documents.")

    def search(
        self,
        collection: str,
        query: str,
        top_k: int = 5,
        filter_dept: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search `collection` for the `top_k` most similar chunks to `query`.

        Args:
            collection  : 'policy_docs' or 'resolved_complaints'
            query       : natural language query string
            top_k       : number of results to return
            filter_dept : if set, only return results from this department

        Returns:
            List of dicts with keys: text, score, department, source, chunk_id
        """
        embeddings, metas = self._get(collection)

        if embeddings.shape[0] == 0:
            return []

        model = _get_model()
        query_vec = model.encode(query, convert_to_numpy=True).astype(np.float32)
        scores    = self._cosine_similarity(query_vec, embeddings)  # (N,)

        # Apply department filter
        if filter_dept:
            mask = np.array([
                1.0 if m.get("department") == filter_dept else 0.0
                for m in metas
            ], dtype=np.float32)
            scores = scores * mask

        # Top-k indices (descending score)
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            if score < 0.01:    # skip near-zero matches
                continue
            entry = {
                "text":       metas[idx].get("text", ""),
                "score":      round(score, 4),
                "department": metas[idx].get("department", ""),
                "source":     metas[idx].get("source", ""),
                "chunk_id":   int(idx),
            }
            results.append(entry)

        return results

    def clear(self, collection: str):
        """Delete all documents in a collection (disk + cache)."""
        self._cache[collection] = (np.empty((0, 384), dtype=np.float32), [])
        self._save(collection)
        print(f"[VectorStore] Cleared collection '{collection}'.")

    def collections_info(self) -> Dict[str, int]:
        """Return count of documents per known collection."""
        info = {}
        store_dir = _STORE_DIR
        for fname in os.listdir(store_dir):
            if fname.endswith("_metadata.json"):
                cname = fname.replace("_metadata.json", "")
                info[cname] = self.count(cname)
        return info
