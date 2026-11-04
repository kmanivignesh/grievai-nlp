# 💾 Embeddings Storage Guide

## 📍 Where Embeddings Are Saved

### **Location**: `Application/rag/vector_store/`

The embeddings are stored in **4 files** in this directory:

```
Application/rag/vector_store/
├── policy_docs_embeddings.npy         (96 KB)  ← Policy document embeddings
├── policy_docs_metadata.json          (86 KB)  ← Metadata (dept, source, text)
├── resolved_complaints_embeddings.npy (128 B)  ← Past complaint embeddings (empty)
└── resolved_complaints_metadata.json  (2 B)    ← Metadata for complaints (empty)
```

---

## 📊 Current Storage Status

### **Policy Documents Collection**

| File | Size | Contents | Tracked in Git? |
|------|------|----------|-----------------|
| `policy_docs_embeddings.npy` | 96 KB | 64 document embeddings (384-dim) | ❌ No (`.gitignore`) |
| `policy_docs_metadata.json` | 86 KB | Text + metadata for 64 chunks | ✅ Yes (tracked) |

**Details**:
- **64 documents** indexed
- **384 dimensions** per embedding (all-MiniLM-L6-v2 model)
- **Float32 format** (4 bytes × 384 × 64 = 98,304 bytes = 96 KB)
- **8 departments** covered (RailMinIndia, RBI, TRAI, Delhi Police, etc.)

### **Resolved Complaints Collection**

| File | Size | Contents | Tracked in Git? |
|------|------|----------|-----------------|
| `resolved_complaints_embeddings.npy` | 128 B | Empty array (0, 384) | ❌ No (`.gitignore`) |
| `resolved_complaints_metadata.json` | 2 B | Empty list `[]` | ✅ Yes (tracked) |

**Status**: Empty (ready to be populated with past resolved complaints)

---

## 🗂️ File Format Details

### **1. Embeddings (.npy files)**

**Format**: NumPy binary array (`.npy`)
**Shape**: `(N, 384)` where N = number of documents
**Data type**: `float32`

```python
import numpy as np

# Load embeddings
embeddings = np.load('Application/rag/vector_store/policy_docs_embeddings.npy')

print(f"Shape: {embeddings.shape}")       # (64, 384)
print(f"Data type: {embeddings.dtype}")   # float32
print(f"Size: {embeddings.nbytes / 1024:.1f} KB")  # 96.0 KB
```

**Example values** (first 5 dimensions of first document):
```
[0.02314567, -0.01234589, 0.05678912, -0.03456789, 0.01234567, ...]
```

### **2. Metadata (.json files)**

**Format**: JSON array
**Structure**: List of metadata dictionaries

```json
[
  {
    "text": "INDIAN RAILWAYS — PASSENGER GRIEVANCE POLICY...",
    "department": "RailMinIndia",
    "source": "policy.txt",
    "chunk_idx": 0
  },
  {
    "text": "4. TRAIN DELAY COMPENSATION...",
    "department": "RailMinIndia",
    "source": "policy.txt",
    "chunk_idx": 1
  },
  ...
]
```

**Fields**:
- `text`: Full text of the chunk (200 words)
- `department`: Which department (RailMinIndia, RBI, etc.)
- `source`: Original file (policy.txt, faq.txt, resolution_templates.txt)
- `chunk_idx`: Chunk number within that source file

---

## 🔍 How It Works

### **Storage Architecture**

```
┌─────────────────────────────────────────────────────────────┐
│                   VECTOR STORE ARCHITECTURE                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. TEXT DOCUMENTS (Knowledge Base)                          │
│     Application/knowledge_base/RailMinIndia/policy.txt       │
│                           ↓                                  │
│  2. CHUNKING (200 words per chunk)                          │
│     "INDIAN RAILWAYS — PASSENGER GRIEVANCE POLICY..."        │
│                           ↓                                  │
│  3. EMBEDDING (sentence-transformers)                        │
│     [0.023, -0.012, 0.056, ...] (384 dimensions)            │
│                           ↓                                  │
│  4. SAVE TO DISK                                             │
│     ├─ policy_docs_embeddings.npy  (NumPy array)            │
│     └─ policy_docs_metadata.json   (Text + metadata)        │
│                           ↓                                  │
│  5. SEARCH (At query time)                                   │
│     User query: "Train delayed, need refund"                 │
│     ↓ Encode query to 384-dim embedding                      │
│     ↓ Compute cosine similarity with all 64 embeddings       │
│     ↓ Return top-3 most similar chunks                       │
│     Result: RailMinIndia policy chunks about refunds         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### **Code Implementation**

**From `Application/rag/vector_store.py` (lines 27-60)**:

```python
# Storage directory
_THIS_DIR   = os.path.dirname(os.path.abspath(__file__))
_STORE_DIR  = os.path.join(_THIS_DIR, "vector_store")
# Result: Application/rag/vector_store/

# File paths
def _emb_path(collection: str) -> str:
    return os.path.join(_STORE_DIR, f"{collection}_embeddings.npy")
    # Example: Application/rag/vector_store/policy_docs_embeddings.npy

def _meta_path(collection: str) -> str:
    return os.path.join(_STORE_DIR, f"{collection}_metadata.json")
    # Example: Application/rag/vector_store/policy_docs_metadata.json

# Save embeddings
def _save(self, collection: str):
    embeddings, metadata = self._cache[collection]
    np.save(_emb_path(collection), embeddings)      # Save NumPy array
    with open(_meta_path(collection), "w") as f:
        json.dump(metadata, f, indent=2)            # Save metadata JSON
```

---

## 🚫 Git Tracking Strategy

### **What's IGNORED** (not pushed to GitHub):

```gitignore
# .gitignore (lines 249-250)
Application/rag/vector_store/*.npy    # Embedding arrays (96 KB, regenerable)
Application/rag/vector_store/*.pkl    # Pickle files (if any)
```

**Reason**: 
- `.npy` files are **binary** and **large**
- Can be **regenerated** from knowledge base text
- Avoids bloating repository size

### **What's TRACKED** (pushed to GitHub):

```gitignore
# .gitignore (line 253)
!Application/rag/vector_store/*.json   # Metadata files (86 KB, important)
```

**Reason**:
- `.json` files are **human-readable**
- Contains the **actual text** of documents
- Small size (86 KB compressed well)
- Important for debugging and understanding what's indexed

---

## 📦 How to Rebuild Embeddings

If the `.npy` files are missing (e.g., after cloning from GitHub), rebuild them:

### **Method 1: Run Build Script**

```bash
cd Application
python rag/build_index.py
```

**Output**:
```
[VectorStore] Loading embedding model from local cache...
[VectorStore] Model loaded.
[Builder] Building policy_docs index from knowledge_base/...
[Builder] Found 8 departments
[Builder] Processing RailMinIndia: 3 files
[Builder] Processing RBI: 3 files
...
[VectorStore] 'policy_docs' now has 64 documents.
[Builder] Index built successfully!

Index Statistics:
  policy_docs: 64 documents
  resolved_complaints: 0 documents
```

This will regenerate:
- `policy_docs_embeddings.npy` (96 KB)
- `policy_docs_metadata.json` (86 KB, already tracked)

### **Method 2: Auto-rebuild on First Query**

The system **automatically builds** the index if missing:

```bash
cd Application
python app.py
# Navigate to http://localhost:5000/complaint
# Submit a complaint
# → Vector store automatically built if .npy files missing
```

---

## 💾 Disk Space Usage

### **Current Storage**

```
Total: 184 KB (0.18 MB)

Breakdown:
  policy_docs_embeddings.npy          96 KB  (51.8%)
  policy_docs_metadata.json           86 KB  (46.5%)
  resolved_complaints_embeddings.npy   0.1 KB (0.06%)
  resolved_complaints_metadata.json    0.002 KB (0.001%)
```

### **Projected Growth**

If you add more documents:

| Documents | Embeddings Size | Metadata Size | Total |
|-----------|-----------------|---------------|-------|
| 64 (current) | 96 KB | 86 KB | 182 KB |
| 100 | 150 KB | 134 KB | 284 KB |
| 500 | 750 KB | 670 KB | 1.4 MB |
| 1,000 | 1.5 MB | 1.3 MB | 2.8 MB |
| 10,000 | 15 MB | 13 MB | 28 MB |

**Formula**:
- Embeddings: `N × 384 × 4 bytes` (float32)
- Metadata: `N × ~1.4 KB` (avg JSON text per document)

---

## 🔧 Management Commands

### **Check Current Index**

```bash
cd Application
python -c "
from rag.vector_store import VectorStore
store = VectorStore()
print(store.info())
"
```

**Output**:
```python
{
  'policy_docs': 64,
  'resolved_complaints': 0
}
```

### **View Sample Embeddings**

```python
import numpy as np

# Load policy embeddings
emb = np.load('Application/rag/vector_store/policy_docs_embeddings.npy')

print(f"Shape: {emb.shape}")           # (64, 384)
print(f"First embedding (5 dims):")
print(emb[0, :5])                       # [0.023, -0.012, 0.056, -0.034, 0.012]
```

### **Search the Index**

```python
from rag.vector_store import VectorStore

store = VectorStore()
results = store.search(
    collection='policy_docs',
    query='Train delayed, need refund',
    department='RailMinIndia',  # Optional filter
    top_k=3
)

for r in results:
    print(f"Score: {r['score']:.3f}")
    print(f"Dept: {r['department']}")
    print(f"Text: {r['text'][:100]}...")
    print()
```

### **Clear and Rebuild**

```bash
cd Application

# Clear all embeddings
python -c "
from rag.vector_store import VectorStore
store = VectorStore()
store.clear('policy_docs')
store.clear('resolved_complaints')
"

# Rebuild from scratch
python rag/build_index.py
```

---

## 🌐 Production Considerations

### **For Deployment**

1. **Include in deployment package**:
   - ✅ Keep `.json` files (metadata)
   - ❌ Don't need `.npy` files (rebuild on server)

2. **Rebuild embeddings on server**:
   ```bash
   # In deployment script
   cd Application
   python rag/build_index.py
   ```

3. **Or pre-build and include**:
   - If you want faster deployment, include `.npy` files
   - Add them to your deployment artifact (zip/tar)
   - Skip the rebuild step

### **For Version Control**

Current strategy ✅:
- `.json` files → **tracked** (human-readable, small)
- `.npy` files → **ignored** (binary, regenerable)

Alternative (if you want to track everything):
```bash
# Remove from .gitignore
# .gitignore
# Application/rag/vector_store/*.npy  ← Comment this line

# Then commit
git add Application/rag/vector_store/*.npy
git commit -m "Track embedding files"
```

**Trade-off**:
- ✅ Faster deployment (no rebuild needed)
- ❌ Larger repository size (96 KB per collection)
- ❌ Harder to review changes (binary files)

---

## 🔍 Inspection Tools

### **View JSON Metadata**

```bash
# Pretty-print first document
python -c "
import json
with open('Application/rag/vector_store/policy_docs_metadata.json') as f:
    data = json.load(f)
print(json.dumps(data[0], indent=2))
"
```

### **Analyze Embeddings**

```python
import numpy as np

emb = np.load('Application/rag/vector_store/policy_docs_embeddings.npy')

print(f"Documents: {emb.shape[0]}")
print(f"Dimensions: {emb.shape[1]}")
print(f"Mean: {emb.mean():.6f}")
print(f"Std: {emb.std():.6f}")
print(f"Min: {emb.min():.6f}")
print(f"Max: {emb.max():.6f}")
```

---

## 📚 Summary

**Embeddings Location**: `Application/rag/vector_store/`

**Current Status**:
- ✅ 64 policy documents embedded (96 KB)
- ✅ 0 resolved complaints embedded (empty)
- ✅ Metadata tracked in Git (86 KB)
- ✅ Embeddings ignored in Git (regenerable)

**Key Points**:
1. Embeddings are **NumPy arrays** saved as `.npy` files
2. Metadata is **JSON** saved as `.json` files
3. `.npy` files are **gitignored** (binary, regenerable)
4. `.json` files are **tracked** (text, important)
5. Can be **rebuilt** with `python rag/build_index.py`

---

**Files Involved**:
- Storage: `Application/rag/vector_store/` (4 files)
- Code: `Application/rag/vector_store.py` (storage class)
- Builder: `Application/rag/build_index.py` (index builder)
- Config: `.gitignore` (lines 249-253)
