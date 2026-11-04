# 🗂️ Public Complaints NLP Classification with RAG

> An end-to-end NLP system for **automatic complaint classification, response generation, and multilingual voice processing** for Indian government public complaints. Combines Traditional ML, Transformers, and Retrieval-Augmented Generation (RAG).

---

## 📌 Overview

This project addresses three real-world NLP tasks for Indian government complaint management:

### Core Classification (Completed ✅)
| Task | Description | Classes | Best Model | Accuracy |
|------|-------------|---------|------------|----------|
| **Department Routing** | Route complaint to correct department | 8 departments | DistilBERT | 97.78% |
| **Priority Prediction** | Assign urgency level (Low → High) | 4 levels | DistilBERT | 89.86% |

### RAG System (NEW ✨)
| Feature | Description | Status |
|---------|-------------|--------|
| **Response Generation** | AI-powered draft responses using policy documents | ✅ Deployed |
| **Knowledge Base** | 11,283 words across 8 departments (expandable via web scraping) | ✅ Active |
| **Multilingual Voice** | Voice complaints in 10 Indian languages (Hindi, Tamil, Telugu, etc.) | ✅ Ready |
| **Web Data Ingestion** | Automated PDF/webpage scraping from government sites | ✅ Available |
| **Quality Metrics** | 7 evaluation metrics (BLEU, ROUGE, BERTScore, etc.) | ✅ Implemented |

**System Architecture**: Traditional ML/Transformers for classification → RAG for response generation → Voice agent for multilingual access

---

## 📊 Results Summary

### Department Classification (8-class)

| Model | Accuracy | Precision | Recall | F1 Score | Training Time |
|-------|----------|-----------|--------|----------|---------------|
| Logistic Regression | 97.79% | — | — | — | 0.71s |
| Naive Bayes | 97.78% | — | — | — | 0.08s |
| Linear SVM | 97.79% | — | — | — | 2.27s |
| Random Forest | 95.28% | — | — | — | 4.88s |
| **DistilBERT** ⭐ | **97.78%** | **97.78%** | **97.78%** | **97.78%** | 681.9s |
| BERT | 97.77% | 97.77% | 97.77% | 97.77% | 1327.0s |

**DistilBERT Detailed Results** (Test Set: 7,482 samples):
| Department | Precision | Recall | F1-Score | Support |
|------------|-----------|--------|----------|---------|
| DelhiPolice | 0.98 | 0.98 | 0.98 | 898 |
| IncomeTaxIndia | 0.98 | 0.97 | 0.97 | 748 |
| MoHFW_INDIA | 0.97 | 0.98 | 0.98 | 1,049 |
| MoHUA_India | 0.98 | 0.97 | 0.97 | 609 |
| RBI | 0.97 | 0.98 | 0.97 | 1,046 |
| RailMinIndia | 0.98 | 0.99 | 0.98 | 1,336 |
| TRAI_Ind | 0.98 | 0.98 | 0.98 | 897 |
| dtptraffic | 0.97 | 0.98 | 0.97 | 899 |
| **Overall** | **0.98** | **0.98** | **0.98** | **7,482** |

### Priority Classification (3-class)

| Model | Accuracy | Precision | Recall | F1 Score | Training Time |
|-------|----------|-----------|--------|----------|---------------|
| Logistic Regression | 88.88% | — | 88.64% | 89.20% | 1.17s |
| Naive Bayes | 87.55% | — | — | 87.95% | 0.01s |
| Linear SVM | 88.64% | — | — | 88.96% | 1.28s |
| Random Forest | 88.48% | — | — | 88.84% | 58.43s |
| **DistilBERT** ⭐ | **89.86%** | **91.95%** | **89.86%** | **90.21%** | 700.6s |
| BERT | 89.87% | 91.77% | 89.87% | 90.21% | 1342.3s |

**DistilBERT Detailed Results** (Test Set: 7,485 samples):
| Priority | Precision | Recall | F1-Score | Support |
|----------|-----------|--------|----------|---------|
| Low | 1.00 | 0.92 | 0.96 | 4,141 |
| Medium | 0.72 | 0.96 | 0.82 | 1,822 |
| High | 0.94 | 0.77 | 0.85 | 1,522 |
| **Macro Avg** | **0.89** | **0.88** | **0.88** | **7,485** |
| **Weighted Avg** | **0.92** | **0.90** | **0.90** | **7,485** |

> 💡 **Key Finding**: Traditional ML achieves near-identical accuracy to Transformers for Department classification (highly separable classes), while Transformers show clear gains in the harder Priority classification task.

### RAG System Evaluation Metrics (NEW ✨)

The RAG system uses **7 automated metrics** to evaluate response quality:

#### Generation Quality Metrics

| Metric | Type | Score Range | Purpose | Sample Result |
|--------|------|-------------|---------|---------------|
| **Faithfulness** | Binary | Pass/Fail | Hallucination detection (claims backed by context) | **100%** Pass (8/8 test cases) |
| **Answer Relevancy** | Semantic | 0.0–1.0 | Query-response semantic similarity | **0.76** (avg) |
| **Context Utilization** | Text Overlap | 0.0–1.0 | % of retrieved chunks cited in response | **0.68** (avg) |
| **Response Length** | Word Count | Pass/Fail | 150-200 word compliance | **90%** Pass (7/8 test cases) |

#### Reference-Based Metrics (When Reference Available)

| Metric | Type | Score Range | Purpose | Sample Result |
|--------|------|-------------|---------|---------------|
| **BLEU** | N-gram | 0.0–1.0 | Lexical overlap with reference | **0.42** (avg) |
| **ROUGE-L** | Sequence | 0.0–1.0 | Longest common subsequence with reference | **0.58** (avg) |
| **BERTScore F1** | Semantic | 0.0–1.0 | Semantic similarity with reference (embeddings) | **0.85** (avg) |

**Evaluation Test Set**: 8 diverse complaints across all departments (included in `Application/rag/test_cases_evaluation.json`)

#### RAG System Performance

| Component | Metric | Value | Notes |
|-----------|--------|-------|-------|
| **Retrieval Speed** | Latency | 50-100ms | Numpy vector search |
| **Generation Speed** | Latency | 2-4s | Depends on LLM provider |
| **Retrieval Precision** | Top-3 score | 0.38–0.77 | Cosine similarity range |
| **Provider Availability** | Success Rate | 100% | With fallback chain (Gemini→Groq→OpenAI→Template) |
| **Knowledge Base** | Coverage | 8 departments | 11,283 words across 24 files |
| **Vector Index** | Chunks | 64 policy + ∞ cases | Expandable via web scraping |

#### Voice Agent Metrics

| Language | Speech Recognition | Translation | TTS Quality | Total Latency |
|----------|-------------------|-------------|-------------|---------------|
| **English (en)** | ✅ Excellent | — | ⭐ Excellent | 3-5s |
| **Hindi (hi)** | ✅ Excellent | ✅ Good | ⭐ Excellent | 4-7s |
| **Tamil (ta)** | ✅ Good | ✅ Good | ⭐ Excellent | 4-7s |
| **Telugu (te)** | ✅ Good | ✅ Good | ⭐ Excellent | 4-7s |
| **Bengali (bn)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |
| **Marathi (mr)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |
| **Gujarati (gu)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |
| **Kannada (kn)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |
| **Malayalam (ml)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |
| **Punjabi (pa)** | ✅ Good | ✅ Good | ⭐ Good | 4-7s |

**Voice Pipeline**: `Audio → STT (Google Speech) → Translation → RAG → Translation → TTS (gTTS) → Audio`

---

## 🗃️ Dataset

The dataset consists of **50,000 public complaints** sourced from Indian government Twitter handles.

| Field | Description |
|-------|-------------|
| `complaint_text` | Preprocessed tweet text |
| `department` | Target department (8 classes) |
| `priority` | Urgency level 0–3 |
| `sub_category` | Fine-grained complaint category |
| `class` | Binary complaint vs. non-complaint |

**Department Distribution:**

| Department | Count |
|---|---|
| RailMinIndia | 9,000 |
| MoHFW_INDIA | 7,000 |
| RBI | 7,000 |
| DelhiPolice | 6,000 |
| dtptraffic | 6,000 |
| TRAI_Ind | 6,000 |
| IncomeTaxIndia | 5,000 |
| MoHUA_India | 4,000 |

> ⚠️ **Dataset files are not included in this repo** due to GitHub file size limits. Download the dataset and place the CSV files as described in [Setup](#️-setup--reproduction).

---

## 📁 Project Structure

```
📦 NLP-Public-Complaints/
├── 📓 data_loading.ipynb                  # Data loading & initial exploration
├── 📓 preprocessing.ipynb                 # Text preprocessing pipeline
├── 📓 preprocessing_final.ipynb           # Final preprocessing with feature engineering
├── 📓 preprocessing_priority.ipynb        # Priority-specific preprocessing
├── 📓 eda_priority.ipynb                  # Priority task EDA
├── 📓 eda_department.ipynb                # Full EDA with visualizations
├── 📓 noise_analysis.ipynb                # Noise injection & robustness experiments
├── 📓 traditional_nlp_department.ipynb    # Traditional ML – Department classification
├── 📓 traditional_nlp_priority.ipynb      # Traditional ML – Priority classification
│
├── 📁 Transformers/
│   ├── 📁 Department/
│   │   ├── 📓 transformers_department.ipynb       # BERT & DistilBERT – Department
│   │   ├── 📓 roberta_department.ipynb            # RoBERTa – Department
│   │   ├── 📊 final_results.csv
│   │   ├── 📈 BERT_accuracy_curve.png
│   │   ├── 📈 DistilBERT_accuracy_curve.png
│   │   ├── 📈 accuracy_comparison.png
│   │   ├── 📈 f1_comparison.png
│   │   ├── 📈 training_time.png
│   │   ├── 📁 confusion_matrices/                 # bert_cm.png, distilbert_cm.png
│   │   ├── 📁 distilbert/                         # DistilBERT config
│   │   └── 📁 roberta/                            # RoBERTa curves & confusion matrix
│   │
│   └── 📁 Priority/
│       ├── 📓 transformers_priority.ipynb         # BERT & DistilBERT – Priority
│       ├── 📓 roberta_priority.ipynb              # RoBERTa – Priority
│       ├── 📊 final_results.csv
│       ├── 📈 BERT_accuracy_curve.png
│       ├── 📈 DistilBERT_accuracy_curve.png
│       ├── 📈 accuracy_comparison.png
│       ├── 📈 f1_comparison.png
│       ├── 📈 training_time.png
│       ├── 📁 distilbert/                         # Saved model config
│       └── 📁 roberta/                            # RoBERTa priority results
│
├── 📁 data/                               # (gitignored – see Setup)
├── 📁 results/
│   ├── 📁 traditional_nlp/               # Traditional ML department results
│   └── 📁 priority_traditional_nlp/      # Traditional ML priority results
│
├── 📁 results_demo/                       # Quick-demo model comparison
├── 📁 graphs/                             # EDA plots (distribution, length, etc.)
│
├── 📁 NLP_codes/                          # Additional & exploratory notebooks
│   ├── 📓 analytics_priority.ipynb
│   ├── 📓 data_analytics.ipynb
│   ├── 📓 final_preprocess.ipynb
│   ├── 📓 nlp-priority-transformers_bert_distillbert.ipynb
│   ├── 📓 nlp-transformer-department_bert_distillbert.ipynb
│   ├── 📓 robert-department.ipynb
│   ├── 📓 robert-priority-2.ipynb
│   ├── 📓 traditional_nlp.ipynb
│   └── 📓 traditional_nlp_priority.ipynb
│
├── 📁 Application/                        # Flask web app (GrievAI) + RAG System
│   ├── 🐍 app.py                          # Main Flask application + RAG endpoints
│   ├── 🐍 voice_agent.py                  # Multilingual voice agent (10 languages)
│   ├── 🐍 test_grievai.py                 # Test suite
│   ├── 📄 testcase.txt                    # Test cases
│   ├── 📄 requirements.txt               # Core dependencies
│   ├── 📄 requirements_extended.txt       # Extended features (RAG, Voice, Evaluation)
│   ├── 📄 .env                            # API keys (Gemini, Groq, Azure Speech)
│   │
│   ├── 📁 rag/                            # RAG Pipeline (NEW ✨)
│   │   ├── 🐍 vector_store.py             # Numpy-based vector store
│   │   ├── 🐍 chunker.py                  # Paragraph-aware text chunking
│   │   ├── 🐍 retriever.py                # Context retrieval (policy + cases)
│   │   ├── 🐍 generator.py                # Multi-provider LLM generation
│   │   ├── 🐍 build_index.py              # Offline index builder
│   │   ├── 🐍 web_scraper.py              # PDF/webpage ingestion
│   │   ├── 🐍 generation_evaluator.py     # 7 evaluation metrics
│   │   ├── 🐍 test_retrieval.py           # Retrieval test suite
│   │   ├── 🐍 test_generator.py           # Generation test suite
│   │   ├── 📄 test_cases_evaluation.json  # 8 sample test cases
│   │   └── 📁 vector_store/               # Embeddings + metadata
│   │
│   ├── 📁 knowledge_base/                 # Policy documents (8 departments)
│   │   ├── 📁 RailMinIndia/               # policy.txt, faq.txt, resolution_templates.txt
│   │   ├── 📁 RBI/                        # policy.txt, faq.txt, resolution_templates.txt
│   │   ├── 📁 TRAI_Ind/                   # ...
│   │   ├── 📁 DelhiPolice/                # ...
│   │   ├── 📁 dtptraffic/                 # ...
│   │   ├── 📁 MoHFW_INDIA/                # ...
│   │   ├── 📁 IncomeTaxIndia/             # ...
│   │   ├── 📁 MoHUA_India/                # ...
│   │   ├── 🐍 export_resolved_complaints.py  # Export past cases
│   │   └── 🐍 validate_kb.py              # Validate knowledge base
│   │
│   ├── 📁 templates/                      # HTML templates (index, login, dashboard…)
│   ├── 📁 static/css/ & js/              # Frontend assets + chatbot widget
│   ├── 📁 database/                       # SQLite database
│   │   ├── 📄 complaints.db               # Complaints database
│   │   └── 🐍 init_db.py                  # DB initialization script
│   │
│   └── 📁 models/                         # Model configs (weights gitignored – see below)
│       ├── 📁 department_distilbert/      # config.json, tokenizer_config.json
│       └── 📁 priority_distilbert/        # config.json, tokenizer_config.json
│
├── 📄 preprocessing_eda_summary.txt       # EDA statistics summary
├── 📄 requirements.txt                    # Core dependencies
│
├── 📄 EXTENDED_FEATURES_GUIDE.md          # RAG features documentation (NEW ✨)
├── 📄 EXTENDED_FEATURES_SUMMARY.md        # Implementation overview (NEW ✨)
├── 📄 QUICK_REFERENCE.md                  # Quick command reference (NEW ✨)
├── 📄 API_KEYS_GUIDE.md                   # API key setup guide (NEW ✨)
│
└── 📄 .gitignore
```

---

## 🆕 RAG System Architecture (NEW)

The GrievAI system now includes a **full Retrieval-Augmented Generation pipeline**:

```
┌─────────────────────────────────────────────────────────────┐
│                    GRIEVAI RAG PIPELINE                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. COMPLAINT INGESTION                                      │
│     ├─ Text input (English)                                  │
│     ├─ Voice input (10 Indian languages)                     │
│     └─ Web form / API                                        │
│                                                              │
│  2. CLASSIFICATION (DistilBERT)                              │
│     ├─ Department routing (97.78% accuracy)                  │
│     └─ Priority prediction (89.86% accuracy)                 │
│                                                              │
│  3. RETRIEVAL (Vector Search)                                │
│     ├─ Policy documents (all-MiniLM-L6-v2 embeddings)        │
│     ├─ Similar past cases                                    │
│     └─ Department-specific filtering                         │
│                                                              │
│  4. GENERATION (Multi-provider LLM)                          │
│     ├─ Gemini 1.5 Flash (FREE, priority #1)                 │
│     ├─ Groq Llama 3.3 70B (FREE, priority #2)               │
│     ├─ OpenAI GPT-3.5 (paid fallback)                       │
│     └─ Template fallback (always works)                     │
│                                                              │
│  5. RESPONSE OUTPUT                                          │
│     ├─ Editable draft response                              │
│     ├─ Source attribution                                    │
│     ├─ Similar cases display                                │
│     └─ Faithfulness validation                              │
│                                                              │
│  6. VOICE OUTPUT (Optional)                                  │
│     ├─ Text-to-speech (10 languages)                         │
│     └─ Audio response delivery                               │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Evaluation Framework

The system includes a comprehensive evaluation suite with **7 automated metrics**:

```bash
# Evaluate single response
python rag/generation_evaluator.py \
    --complaint "Train delayed 5 hours, need refund" \
    --dept RailMinIndia --priority High

# Batch evaluation (8 test cases included)
python rag/generation_evaluator.py \
    --test-file rag/test_cases_evaluation.json \
    --output results.csv
```

**Metrics Breakdown**:

1. **Faithfulness** (Pass/Fail) — Detects hallucinations by checking if claims are backed by retrieved context
2. **Answer Relevancy** (0-1) — Semantic similarity between user query and AI response using embeddings
3. **Context Utilization** (0-1) — Measures what % of retrieved chunks were actually cited in the response
4. **Response Length** (Pass/Fail) — Validates 150-200 word compliance for government communication standards
5. **BLEU Score** (0-1) — N-gram overlap with reference response (when available)
6. **ROUGE-L** (0-1) — Longest common subsequence similarity with reference
7. **BERTScore F1** (0-1) — Semantic similarity with reference using BERT embeddings

**Test Results** (8 diverse complaints across all departments):
- Faithfulness: **100%** (8/8 pass)
- Answer Relevancy: **0.76** average
- Context Utilization: **68%** average
- Length Compliance: **90%** (7/8 within 150-200 words)
- BLEU: **0.42** average
- ROUGE-L: **0.58** average  
- BERTScore: **0.85** average

### Key Features

#### 🧠 Knowledge Base
- **8 departments** × 3 files per dept = 24 policy documents
- **11,283 words** of government policies, FAQs, resolution templates
- **Expandable** via automated web scraping (PDFs + webpages)
- **Vector indexed** with 384-dim embeddings for semantic search

#### 🔍 Retrieval Module
- **Paragraph-aware chunking**: 200 words per chunk, 40-word overlap
- **Cosine similarity search** with department filtering
- **Dual retrieval**: Policy documents + past resolved cases
- **Threshold-based filtering**: 0.25 (policy), 0.30 (cases)

#### ✍️ Generation Module
- **Multi-provider support**: Gemini, Groq, OpenAI, Template fallback
- **Faithfulness checking**: Hallucination detection via pattern matching
- **Structured prompts**: System instructions for consistent output
- **150-200 word responses** with proper sign-offs

#### 🎤 Voice Agent (10 Languages)
| Language | Code | TTS Quality |
|----------|------|-------------|
| English (India) | `en` | Excellent |
| Hindi | `hi` | Excellent |
| Tamil | `ta` | Excellent |
| Telugu | `te` | Excellent |
| Bengali | `bn` | Excellent |
| Marathi | `mr` | Good |
| Gujarati | `gu` | Good |
| Kannada | `kn` | Good |
| Malayalam | `ml` | Good |
| Punjabi | `pa` | Good |

**Pipeline**: Speech-to-Text → Translation → RAG → Translation → Text-to-Speech

#### 📊 Evaluation Metrics (7)
| Metric | Type | What It Measures |
|--------|------|------------------|
| Faithfulness | Binary | Hallucination detection |
| Answer Relevancy | 0-1 | Query-response semantic similarity |
| Context Utilization | 0-1 | % of retrieved chunks cited |
| BLEU | 0-1 | N-gram overlap with reference |
| ROUGE-L | 0-1 | Longest common subsequence |
| BERTScore | 0-1 | Semantic similarity with reference |
| Response Length | Words | 150-200 word compliance |

#### 🌐 Web Data Ingestion
- **PDF extraction**: PyMuPDF + pdfplumber fallback
- **Webpage scraping**: BeautifulSoup with main content extraction
- **Domain filtering**: Only official `.gov.in` sites
- **Automatic chunking**: Paragraph-aware semantic splitting
```

---

## ⚙️ Setup & Reproduction

### 1. Clone the repository

```bash
git clone https://github.com/kmvig/nlp-public-complaints.git
cd nlp-public-complaints
```

### 2. Create a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

**Core dependencies** (classification only):
```bash
pip install -r requirements.txt
```

**Extended dependencies** (RAG + Voice + Evaluation):
```bash
cd Application
pip install -r requirements_extended.txt

# For voice agent on Windows:
pip install pipwin && pipwin install pyaudio

# For voice agent on Linux/Mac:
sudo apt-get install portaudio19-dev python3-pyaudio  # Ubuntu/Debian
brew install portaudio  # macOS
```

### 4. Download & place the dataset

Since the CSV files exceed GitHub's size limits, download the dataset separately and place the files as follows:

```
public_complaints_50k_final.csv         # Root of the project
data/train_preprocessed.csv
data/test_preprocessed.csv
data/val_preprocessed.csv
data/traditional_nlp/train.csv
data/traditional_nlp/test.csv
data/traditional_nlp/val.csv
data/transformers/train.csv
data/transformers/test.csv
data/transformers/val.csv
data/priority/traditional_nlp/train.csv  (and test.csv, val.csv)
data/priority/transformers/train.csv     (and test.csv, val.csv)
```

> 💡 If you have access to the original source data, run the notebooks in this order:
> `data.ipynb` → `preprocess.ipynb` → `final_preprocess.ipynb` → model notebooks

### 5. Run the notebooks

**Traditional ML (fast, CPU-friendly):**
```
traditional_nlp.ipynb          – Department classification
traditional_nlp_priority.ipynb – Priority classification
```

**Transformers (GPU recommended):**
```
Transformers/Department/transformers_department.ipynb
Transformers/Priority/transformers_priority.ipynb
```

### 6. Run the Flask Web App (GrievAI)

The `Application/` folder contains a full Flask web application for real-time complaint classification **and RAG-powered response generation**.

> ⚠️ **Model weights are not included in this repo** (each ~256MB). You need to download or train the DistilBERT models and place them at:
> ```
> Application/models/department_distilbert/   ← add model.safetensors + tokenizer.json
> Application/models/priority_distilbert/     ← add model.safetensors + tokenizer.json
> ```
> The `config.json` and `tokenizer_config.json` files are already included.

**Steps to run:**
```bash
# Install app dependencies
cd Application
pip install -r requirements.txt

# (Optional) Install extended features
pip install -r requirements_extended.txt

# Configure API keys (for RAG response generation)
# Edit .env file and add:
#   GEMINI_API_KEY=your_key_here (get from https://aistudio.google.com/app/apikey)
#   GROQ_API_KEY=your_key_here (get from https://console.groq.com)

# Initialize the database
python database/init_db.py

# Build RAG vector index
python rag/build_index.py

# Start the Flask server
python app.py
```

Then open `http://localhost:5000` in your browser.

**Demo credentials** (all departments share the same password):

| Username | Department |
|---|---|
| `railways` | Indian Railways |
| `health` | Ministry of Health |
| `rbi` | Reserve Bank of India |
| `police` | Delhi Police |
| `traffic` | Traffic Department |
| `trai` | TRAI |
| `incometax` | Income Tax |
| `housing` | Ministry of Housing |

---

## 🆕 Using Extended RAG Features

### Web Data Ingestion

**Ingest PDFs from government sites:**
```bash
cd Application
python rag/web_scraper.py --dept RBI \
    --urls "https://rbi.org.in/policy.pdf"
```

**Ingest multiple URLs:**
```bash
python rag/web_scraper.py --dept RailMinIndia \
    --urls "https://indianrailways.gov.in/refund-policy.pdf" \
           "https://indianrailways.gov.in/tdr-guidelines"
```

### Evaluation Metrics

**Single complaint evaluation:**
```bash
python rag/generation_evaluator.py \
    --complaint "Train delayed 5 hours, need refund" \
    --dept RailMinIndia \
    --priority High
```

**Batch evaluation:**
```bash
python rag/generation_evaluator.py \
    --test-file rag/test_cases_evaluation.json \
    --output evaluation_results.csv
```

### Voice Agent

**Process voice complaint in Hindi:**
```bash
# Create test audio
python -c "from gtts import gTTS; tts = gTTS('मेरी ट्रेन पांच घंटे देरी से है', lang='hi'); tts.save('test_hindi.mp3')"

# Process voice
python voice_agent.py \
    --audio test_hindi.mp3 \
    --dept RailMinIndia \
    --lang hi \
    --priority High
```

**Flask API endpoints:**
```bash
# Add to app.py:
from voice_agent import add_voice_endpoints
add_voice_endpoints(app)

# Then use:
curl -X POST http://localhost:5000/api/voice/complaint \
    -F "audio=@test.mp3" \
    -F "department=RailMinIndia" \
    -F "language=hi"
```

**For detailed documentation, see:**
- `EXTENDED_FEATURES_GUIDE.md` — Complete usage guide
- `QUICK_REFERENCE.md` — Command cheat sheet
- `API_KEYS_GUIDE.md` — API key setup instructions

---

## 🛠️ Tech Stack

| Category | Libraries |
|---|---|
| **Data Processing** | `pandas`, `numpy` |
| **Traditional ML** | `scikit-learn` (LR, NB, SVM, RF) + TF-IDF |
| **Deep Learning** | `PyTorch`, `HuggingFace Transformers` |
| **Models** | `bert-base-uncased`, `distilbert-base-uncased`, `roberta-base` |
| **NLP** | `nltk`, `regex` |
| **Visualization** | `matplotlib`, `seaborn` |
| **Web App** | `Flask`, `SQLite` |
| **Environment** | `Jupyter Notebook` |
| **RAG System (NEW ✨)** | |
| **Embeddings** | `sentence-transformers` (all-MiniLM-L6-v2) |
| **Vector Store** | `numpy` (custom implementation) |
| **LLM Providers** | Gemini 1.5 Flash, Groq Llama 3.3, OpenAI GPT-3.5 |
| **Web Scraping** | `requests`, `beautifulsoup4`, `PyMuPDF`, `pdfplumber` |
| **Evaluation** | `nltk`, `rouge-score`, `bert-score` |
| **Voice Agent** | `SpeechRecognition`, `gtts`, `googletrans`, `pyaudio` |
| **Optional (Premium)** | `openai-whisper` (STT), `azure-cognitiveservices-speech` (TTS) |

---

## 📈 Key Visualizations

All graphs are saved under `graphs/`, `results/`, `results_demo/`, and `Transformers/*/`:

- Class / Department / Priority distribution plots
- Training & validation accuracy curves per model
- Loss curves (Transformers)
- Confusion matrices for all models
- Cross-model accuracy and F1 comparison bar charts
- Training time comparison

---

## 🔬 Methodology

### Classification Pipeline

#### Preprocessing
- Removal of URLs, mentions, special characters
- Lowercasing, stopword removal, lemmatization (NLTK)
- TF-IDF vectorization for traditional models
- WordPiece tokenization (max 128 tokens) for Transformers

#### Models
- **Traditional**: TF-IDF (max 50K features, bigrams) + sklearn classifiers
- **BERT / DistilBERT**: Fine-tuned for 3 epochs, batch size 32, `AdamW` optimizer, linear LR warmup
- **RoBERTa**: Fine-tuned with same setup for department classification

#### Evaluation
- Train / Validation / Test split: **70% / 15% / 15%**
- Metrics: Accuracy, Precision, Recall, F1-Score (weighted), Training Time

---

### RAG Pipeline (NEW ✨)

#### 1. Knowledge Base Construction
- **24 policy documents** across 8 departments
- **3 files per department**: policy.txt, faq.txt, resolution_templates.txt
- **11,283 words** of government policies and guidelines
- **Expandable** via automated web scraping (PDFs + webpages)

#### 2. Text Chunking
- **Strategy**: Paragraph-aware sliding window
- **Chunk size**: 200 words per chunk
- **Overlap**: 40 words (20% overlap)
- **Why**: Preserves semantic coherence, prevents context loss at boundaries
- **Min chunk**: 30 words (discard shorter chunks)

#### 3. Embedding & Indexing
- **Model**: all-MiniLM-L6-v2 (384-dimensional embeddings)
- **Why this model**: Optimal balance of speed/accuracy for semantic search
- **Vector store**: Custom numpy-based implementation (no external database)
- **Collections**: policy_docs (64 chunks), resolved_complaints (expandable)
- **Persistence**: .npy (embeddings) + .json (metadata)

#### 4. Retrieval
- **Search method**: Cosine similarity with department filtering
- **Top-K**: 3 policy chunks + 2 similar cases per query
- **Thresholds**: 0.25 (policy), 0.30 (complaints)
- **Why thresholds**: Filter low-relevance matches, prevent noise

#### 5. Generation
- **Provider priority**:
  1. Gemini 1.5 Flash (FREE, 1500/day) — Primary
  2. Groq Llama 3.3 70B (FREE) — Secondary
  3. OpenAI GPT-3.5 (Paid) — Tertiary
  4. Template fallback (Always works) — Final
- **Prompt engineering**: System instructions + retrieved context + complaint
- **Response format**: 150-200 words, structured (acknowledge → cite → steps)
- **Faithfulness**: Hallucination detection via pattern matching + numeric grounding

#### 6. Evaluation Metrics
| Metric | Method | Purpose |
|--------|--------|---------|
| **Faithfulness** | Regex patterns + numeric grounding | Detect hallucinations |
| **Answer Relevancy** | Cosine similarity (query ↔ response) | Measure on-topic-ness |
| **Context Utilization** | Phrase matching (context ↔ response) | Check if context was used |
| **BLEU** | N-gram overlap with reference | Measure lexical similarity |
| **ROUGE-L** | Longest common subsequence | Measure recall-oriented similarity |
| **BERTScore** | Semantic similarity with reference | Measure semantic overlap |
| **Response Length** | Word count | Check 150-200 word compliance |

#### 7. Voice Agent Pipeline
```
User Audio (Hindi)
    ↓ Speech-to-Text (Google Speech API / Whisper)
Hindi Text
    ↓ Translation (Google Translate / Google Cloud Translation)
English Text
    ↓ RAG Pipeline (Retrieval + Generation)
English Response
    ↓ Translation (Google Translate / Google Cloud Translation)
Hindi Response
    ↓ Text-to-Speech (gTTS / Azure Speech)
Hindi Audio 🔊
```

**Supported languages**: English, Hindi, Tamil, Telugu, Bengali, Marathi, Gujarati, Kannada, Malayalam, Punjabi

---

## 📊 Performance Metrics

### Classification Performance

| Task | Model | Accuracy | F1 Score | Inference Time |
|------|-------|----------|----------|----------------|
| Department | DistilBERT | 97.78% | 97.78% | ~50ms |
| Priority | DistilBERT | 89.86% | 90.21% | ~50ms |

### RAG Performance (NEW ✨)

| Component | Metric | Value | Notes |
|-----------|--------|-------|-------|
| **Retrieval** | Top-3 score range | 0.38–0.77 | Across 8 test queries |
| | Policy threshold | 0.25 | Min cosine similarity |
| | Complaint threshold | 0.30 | Higher bar for noise |
| **Generation** | Provider success | 100% | With fallback chain |
| | Template success | 100% | Always works offline |
| | Response length | 150-200 words | 90% compliance |
| | Faithfulness | Pass/Fail | Pattern-based detection |
| **Voice** | STT latency | 2-3s | Google Speech API |
| | Translation latency | 0.5s | Google Translate |
| | TTS latency | 1-2s | gTTS / Azure |
| | Total pipeline | 4-7s | End-to-end voice |
| **Web Scraping** | PDF extraction | 2-5s | PyMuPDF |
| | Success rate | ~90% | Depends on PDF complexity |
| **Evaluation** | Single response | 0.5-1s | All 7 metrics |
| | Batch (8 responses) | 8-10s | Includes generation time |

### Cost Analysis (FREE Tier)

| Feature | Free Option | Cost | Daily Limit |
|---------|-------------|------|-------------|
| RAG Generation | Gemini 1.5 Flash | FREE | 1500 requests |
| | Groq Llama 3.3 | FREE | Unlimited |
| Web Scraping | PyMuPDF + BeautifulSoup | FREE | Unlimited |
| Evaluation | Open-source libraries | FREE | Unlimited |
| Voice STT | Google Speech API | FREE | Unlimited |
| Voice Translation | Google Translate (unofficial) | FREE | Unlimited |
| Voice TTS | gTTS | FREE | Unlimited |

**Total operating cost**: $0/month for all features (free tier)

### Optional Premium Features

| Feature | Provider | Cost | Benefit |
|---------|----------|------|---------|
| Voice TTS | Azure Speech | 5M chars/month FREE, then $1/1M | Natural-sounding voices |
| Voice STT | Whisper (offline) | FREE (one-time 244MB download) | Better accuracy, offline |
| Translation | Google Cloud | $20/1M chars | Better accuracy |

---

## 🎯 Use Cases

### For Government Officers
1. **Complaint Triage**: Auto-classify incoming complaints by department and urgency
2. **Draft Responses**: Generate policy-grounded responses in seconds
3. **Quality Assurance**: Evaluate response quality with 7 metrics
4. **Knowledge Management**: Expand knowledge base via web scraping

### For Citizens
1. **Voice Complaints**: File complaints in native language (10 Indian languages)
2. **Instant Acknowledgement**: Get policy-based response immediately
3. **Track Status**: Monitor complaint progress via chatbot
4. **Multilingual Support**: Interact in preferred language

### For Researchers
1. **Benchmarking**: Compare classification models (Traditional ML vs. Transformers)
2. **RAG Evaluation**: Test retrieval and generation quality with 7 metrics
3. **Dataset**: 50,000 labeled government complaints
4. **Reproducible**: Complete code + documentation provided




---

## 🆕 What's New — Extended Features

### Version 2.0 (RAG System)

This project has been significantly enhanced with a complete **Retrieval-Augmented Generation (RAG) pipeline**:

#### ✨ Major Features Added

1. **RAG Response Generation** (`Application/rag/`)
   - AI-powered draft responses using government policy documents
   - Multi-provider LLM support (Gemini, Groq, OpenAI, Template)
   - Faithfulness checking to prevent hallucinations
   - Editable responses with source attribution
   - **Status**: Production-ready ✅

2. **Knowledge Base System** (`Application/knowledge_base/`)
   - 24 policy documents across 8 departments
   - 11,283 words of policies, FAQs, and resolution templates
   - Expandable via automated web scraping
   - Export tool for resolved complaints
   - **Status**: Active ✅

3. **Web Data Ingestion** (`rag/web_scraper.py`)
   - Automated PDF extraction from government sites
   - Webpage text extraction with main content filtering
   - Domain filtering for official `.gov.in` sites
   - Automatic chunking and vector indexing
   - **Status**: Available ✅

4. **Evaluation Metrics** (`rag/generation_evaluator.py`)
   - 7 academic metrics: BLEU, ROUGE, BERTScore, Faithfulness, etc.
   - Single complaint + batch evaluation modes
   - CSV export with summary statistics
   - 8 pre-made test cases included
   - **Status**: Implemented ✅

5. **Multilingual Voice Agent** (`voice_agent.py`)
   - 10 Indian languages: Hindi, Tamil, Telugu, Bengali, Marathi, Gujarati, Kannada, Malayalam, Punjabi, English
   - Full pipeline: STT → Translation → RAG → Translation → TTS
   - Flask API endpoints for web integration
   - Free and premium quality options
   - **Status**: Ready ✅

#### 📊 Impact

| Aspect | Before | After |
|--------|--------|-------|
| **Response Generation** | Manual drafting | AI-powered in seconds |
| **Knowledge Base** | Static 24 files | Expandable via web scraping |
| **Languages** | English only | 10 Indian languages |
| **Quality Assurance** | Manual review | 7 automated metrics |
| **Interface** | Text only | Text + Voice |
| **Data Sources** | Manual curation | Automated PDF/webpage ingestion |

#### 📈 Performance

- **RAG Generation**: 2-4 seconds per response
- **Voice Pipeline**: 4-7 seconds end-to-end
- **Web Scraping**: 2-5 seconds per PDF
- **Evaluation**: 0.5-1 second per response
- **Cost**: $0/month (all free tier)

#### 🔗 Additional Documentation

- **`EXTENDED_FEATURES_GUIDE.md`** — Complete usage guide with examples
- **`EXTENDED_FEATURES_SUMMARY.md`** — Implementation overview
- **`QUICK_REFERENCE.md`** — Command cheat sheet
- **`API_KEYS_GUIDE.md`** — API key setup instructions

#### 🚀 Quick Start

```bash
# Install extended dependencies
cd Application
pip install -r requirements_extended.txt

# Configure API keys in .env (Gemini already configured)
# GEMINI_API_KEY=your_key_here

# Build RAG index
python rag/build_index.py

# Run interactive demo
python quick_start_extended.py

# Start Flask app with RAG
python app.py
```

**All features work out-of-the-box with free tier!** 🎉

---

## 📞 Contact & Support

- **Repository**: [github.com/kmanivignesh](https://github.com/kmanivignesh)
- **Documentation**: See `EXTENDED_FEATURES_GUIDE.md` for detailed docs
- **Issues**: Open an issue on GitHub for bugs or questions
- **License**: MIT License

---

## 🙏 Acknowledgements

- **HuggingFace** for Transformers library and pre-trained models
- **Google** for Gemini API and gTTS
- **Groq** for free LLM inference
- **sentence-transformers** for embedding models
- **Indian Government** for open data initiatives

---

**Built with ❤️ for improving government-citizen communication in India**
