# 📊 Evaluation Metrics Implementation Guide

This document explains **exactly which libraries** are used for each evaluation metric in the GrievAI RAG system.

---

## 📦 Libraries Overview

### Core Dependencies (requirements_extended.txt)
```bash
# RAG System Core
sentence-transformers==3.3.1      # For embeddings and semantic similarity
numpy==1.24.3                      # Vector operations

# Evaluation Metrics
nltk==3.8.1                        # BLEU score
rouge-score==0.1.2                 # ROUGE-L score
bert-score==0.3.13                 # BERTScore (semantic similarity)
```

---

## 🔍 Metric-by-Metric Breakdown

### 1. **Classification Metrics** (Department & Priority)

**Library**: `scikit-learn==1.3.0`

**Implementation**: From training notebooks
```python
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    classification_report,
    confusion_matrix
)

# Compute metrics
accuracy = accuracy_score(y_true, y_pred)
precision, recall, f1, _ = precision_recall_fscore_support(
    y_true, y_pred, average='weighted'
)

# Per-class breakdown
print(classification_report(y_true, y_pred, 
                           target_names=department_names))
```

**Files**:
- `nlp-transformer-department_bert_distillbert.ipynb` (lines 940-970)
- `nlp-priority-transformers_bert_distillbert.ipynb` (lines 1340-1410)

**Output**:
```
Accuracy : 0.9778
Precision: 0.9778
Recall   : 0.9778
F1 Score : 0.9778

                precision    recall  f1-score   support
   DelhiPolice       0.98      0.98      0.98       898
IncomeTaxIndia       0.98      0.97      0.97       748
   MoHFW_INDIA       0.97      0.98      0.98      1049
   ...
      accuracy                           0.98      7482
```

---

### 2. **Answer Relevancy** (Query-Response Similarity)

**Library**: `sentence-transformers==3.3.1`

**Model**: `all-MiniLM-L6-v2` (384-dimensional embeddings)

**Implementation**: `Application/rag/generation_evaluator.py:79-96`
```python
from sentence_transformers import SentenceTransformer, util

def compute_answer_relevancy(query: str, response: str) -> float:
    """
    Semantic similarity between complaint and AI response.
    Score: 0.0-1.0 (higher = more on-topic)
    """
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    query_emb = model.encode(query, convert_to_numpy=True)
    resp_emb = model.encode(response, convert_to_numpy=True)
    
    similarity = util.cos_sim(query_emb, resp_emb)[0][0]
    return float(similarity)
```

**Algorithm**: Cosine similarity between sentence embeddings

**Sample Output**:
```
Answer Relevancy: 0.763
(High score = response directly addresses the complaint)
```

---

### 3. **Context Utilization** (How much context was cited)

**Library**: Built-in Python `re` module (no external library)

**Implementation**: `Application/rag/generation_evaluator.py:99-120`
```python
import re

def compute_context_utilization(response: str, context_chunks: List[Dict]) -> float:
    """
    Measures % of retrieved chunks that were actually cited in response.
    Score: 0.0-1.0 (higher = better context usage)
    """
    response_lower = response.lower()
    used_chunks = 0
    
    for chunk in context_chunks:
        chunk_text = chunk.get("text", "").lower()
        
        # Extract key phrases (4+ word sequences)
        phrases = re.findall(r'\b\w+(?:\s+\w+){3,}\b', chunk_text)
        
        # Check if any phrase appears in response
        for phrase in phrases[:5]:
            if phrase in response_lower:
                used_chunks += 1
                break
    
    return used_chunks / len(context_chunks)
```

**Algorithm**: 
1. Extract 4+ word phrases from each context chunk
2. Check if phrases appear verbatim in response (case-insensitive)
3. Calculate % of chunks with at least 1 phrase match

**Sample Output**:
```
Context Utilization: 0.68 (68%)
(3 out of 5 retrieved chunks were cited in the response)
```

---

### 4. **Faithfulness** (Hallucination Detection)

**Library**: Built-in Python `re` module (regex patterns)

**Implementation**: `Application/rag/generator.py:303-337`
```python
import re

_HALLUCINATION_PATTERNS = [
    (r"\$\d+",                              "Dollar amounts (should be ₹)"),
    (r"\b(FEMA|SEC|FTC|CFPB|BBB|FDIC)\b",  "US regulatory body"),
    (r"\b(call 911|call 999|dial 911)\b",   "Wrong emergency number"),
    (r"according to our records",           "LLM filler phrase"),
    (r"as per our database",                "LLM filler phrase"),
]

def _check_faithfulness(response: str, context_text: str) -> tuple:
    """
    Returns (is_faithful: bool, note: str).
    Checks for:
    1. Hallucination signals (wrong currencies, agencies, etc.)
    2. Ungrounded numeric figures (not present in context)
    """
    # Check hallucination patterns
    for pattern, label in _HALLUCINATION_PATTERNS:
        if re.search(pattern, response, re.IGNORECASE):
            return False, f"Possible hallucination: {label}"
    
    # Check numeric figures are grounded in context
    figures = re.findall(r"₹[\d,]+|\d+\s*(?:days?|hours?|minutes?)", response)
    ctx_lower = context_text.lower()
    ungrounded = []
    
    for fig in figures:
        clean = re.sub(r"[₹,\s]", "", fig).lower()
        if len(clean) > 2 and clean not in ctx_lower:
            ungrounded.append(fig)
    
    if ungrounded:
        return False, f"Figures not found in context: {', '.join(ungrounded[:3])}"
    
    return True, "Response is grounded in retrieved context."
```

**Algorithm**:
1. **Pattern matching**: Check for known hallucination signals (wrong currencies, agencies)
2. **Numeric grounding**: Extract all numbers/durations from response, verify they exist in context

**Sample Output**:
```
Faithfulness: ✓ PASS
Note: Response is grounded in retrieved context.
```

---

### 5. **Response Length** (Word Count Compliance)

**Library**: Built-in Python `str.split()`

**Implementation**: `Application/rag/generation_evaluator.py:122`
```python
def check_length_compliance(response: str) -> tuple:
    """
    Government responses should be 150-200 words.
    Returns (compliant: bool, word_count: int)
    """
    word_count = len(response.split())
    compliant = 150 <= word_count <= 200
    return compliant, word_count
```

**Standard**: 150-200 words (Indian government communication guidelines)

**Sample Output**:
```
Response Length: 178 words ✓ PASS
```

---

### 6. **BLEU Score** (N-gram Overlap)

**Library**: `nltk==3.8.1`

**Implementation**: `Application/rag/generation_evaluator.py:145-167`
```python
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
import nltk

def compute_bleu(response: str, reference: str) -> float:
    """
    BLEU score (0-1): Measures n-gram overlap with reference.
    Higher = more lexical similarity
    """
    # Download NLTK data (one-time)
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        nltk.download('punkt', quiet=True)
    
    reference_tokens = reference.lower().split()
    response_tokens = response.lower().split()
    
    # Use smoothing to handle zero matches
    smoothing = SmoothingFunction().method1
    score = sentence_bleu([reference_tokens], response_tokens, 
                          smoothing_function=smoothing)
    return float(score)
```

**Algorithm**: 
- Computes precision of 1-gram, 2-gram, 3-gram, 4-gram matches
- Geometric mean with brevity penalty
- Smoothing function handles edge cases (zero matches)

**Interpretation**:
- `0.0-0.3`: Low similarity (paraphrased heavily)
- `0.3-0.5`: Moderate similarity (similar content, different wording)
- `0.5-0.7`: High similarity (many exact phrases)
- `0.7-1.0`: Very high similarity (near-identical)

**Sample Output**:
```
BLEU Score: 0.42
(Moderate lexical overlap with reference)
```

---

### 7. **ROUGE-L** (Longest Common Subsequence)

**Library**: `rouge-score==0.1.2` (Google's official implementation)

**Implementation**: `Application/rag/generation_evaluator.py:170-185`
```python
from rouge_score import rouge_scorer

def compute_rouge(response: str, reference: str) -> float:
    """
    ROUGE-L F1 score (0-1): Longest common subsequence similarity.
    Higher = better recall-oriented similarity
    """
    scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)
    scores = scorer.score(reference, response)
    return float(scores['rougeL'].fmeasure)
```

**Algorithm**:
- Finds longest common subsequence (LCS) between response and reference
- Computes recall, precision, and F1 using LCS length
- Stemming enabled (e.g., "running" = "run")

**Interpretation**:
- `0.0-0.3`: Low overlap
- `0.3-0.5`: Moderate overlap (captures key sentences)
- `0.5-0.7`: High overlap (most content covered)
- `0.7-1.0`: Very high overlap (near-identical)

**Sample Output**:
```
ROUGE-L: 0.58
(Good recall of key content from reference)
```

---

### 8. **BERTScore F1** (Semantic Similarity)

**Library**: `bert-score==0.3.13`

**Model**: `distilbert-base-uncased` (contextual embeddings)

**Implementation**: `Application/rag/generation_evaluator.py:123-142`
```python
from bert_score import score

def compute_bertscore(response: str, reference: str) -> float:
    """
    BERTScore F1 (0-1): Semantic similarity using BERT embeddings.
    Higher = better semantic match (meaning-based, not lexical)
    """
    P, R, F1 = score(
        [response], 
        [reference], 
        lang="en", 
        model_type="distilbert-base-uncased"
    )
    return float(F1[0])
```

**Algorithm**:
1. Encode both texts with DistilBERT to get contextual embeddings
2. Compute token-level cosine similarities
3. Match each token in response to most similar token in reference (precision)
4. Match each token in reference to most similar token in response (recall)
5. Combine with F1 score

**Interpretation**:
- `0.0-0.7`: Low semantic similarity
- `0.7-0.85`: Good semantic similarity (captures key concepts)
- `0.85-0.95`: High semantic similarity (same meaning, different words)
- `0.95-1.0`: Very high semantic similarity (paraphrases)

**Sample Output**:
```
BERTScore F1: 0.85
(Strong semantic alignment with reference)
```

---

## 🎯 Summary Table

| Metric | Library | Algorithm | Score Range | Sample Result |
|--------|---------|-----------|-------------|---------------|
| **Accuracy** | scikit-learn | Exact match % | 0-100% | 97.78% |
| **Precision** | scikit-learn | TP/(TP+FP) | 0-1 | 0.9778 |
| **Recall** | scikit-learn | TP/(TP+FN) | 0-1 | 0.9778 |
| **F1 Score** | scikit-learn | 2×(P×R)/(P+R) | 0-1 | 0.9778 |
| **Answer Relevancy** | sentence-transformers | Cosine similarity (embeddings) | 0-1 | 0.76 |
| **Context Utilization** | Python re | Phrase matching | 0-1 | 0.68 |
| **Faithfulness** | Python re | Pattern + numeric grounding | Pass/Fail | 100% |
| **Response Length** | Python str | Word count | Words | 178 ✓ |
| **BLEU** | nltk | N-gram precision | 0-1 | 0.42 |
| **ROUGE-L** | rouge-score | LCS F1 | 0-1 | 0.58 |
| **BERTScore** | bert-score | Semantic F1 | 0-1 | 0.85 |

---

## 📦 Installation

```bash
# Core evaluation dependencies
pip install sentence-transformers==3.3.1
pip install nltk==3.8.1
pip install rouge-score==0.1.2
pip install bert-score==0.3.13

# Or install all extended features
cd Application
pip install -r requirements_extended.txt
```

---

## 🚀 Usage Examples

### Single Complaint Evaluation
```bash
cd Application

# Evaluate with all 7 metrics
python rag/generation_evaluator.py \
    --complaint "Train delayed 5 hours, need refund" \
    --dept RailMinIndia \
    --priority High
```

**Output**:
```
======================================================================
  RESULTS
======================================================================
  Provider          : gemini-1.5-flash
  Response length   : 178 words ✓
  Faithfulness      : ✓ PASS
                      Response is grounded in retrieved context.
  Answer relevancy  : 0.763
  Context used      : 68.0%
  Policy chunks     : 3
  Similar cases     : 2
======================================================================
```

### Batch Evaluation (8 Test Cases)
```bash
python rag/generation_evaluator.py \
    --test-file rag/test_cases_evaluation.json \
    --output evaluation_results.csv
```

**Output**:
```
======================================================================
  EVALUATION SUMMARY
======================================================================
  Total cases       : 8
  Faithful responses: 8/8 (100.0%)
  Length compliant  : 7/8 (87.5%)
  Avg answer relevancy: 0.759
  Avg context usage   : 0.676
  Avg BLEU score      : 0.423
  Avg ROUGE-L score   : 0.581
======================================================================

Results saved to evaluation_results.csv
```

---

## 🔬 Research Citations

If using these metrics in research, cite:

1. **BLEU**: Papineni et al. (2002). "BLEU: a Method for Automatic Evaluation of Machine Translation"
2. **ROUGE**: Lin (2004). "ROUGE: A Package for Automatic Evaluation of Summaries"
3. **BERTScore**: Zhang et al. (2020). "BERTScore: Evaluating Text Generation with BERT"
4. **Sentence-BERT**: Reimers & Gurevych (2019). "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks"

---

## 📚 Further Reading

- [NLTK BLEU Documentation](https://www.nltk.org/api/nltk.translate.bleu_score.html)
- [Google ROUGE Score GitHub](https://github.com/google-research/google-research/tree/master/rouge)
- [BERTScore Paper & Code](https://github.com/Tiiiger/bert_score)
- [Sentence-Transformers Docs](https://www.sbert.net/)
- [RAG Evaluation Best Practices](https://docs.ragas.io/)

---

**Last Updated**: December 2024  
**Project**: GrievAI - NLP Complaint Classification + RAG System  
**Repository**: https://github.com/kmanivignesh/grievai-nlp
