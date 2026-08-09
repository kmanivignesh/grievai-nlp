# 🗂️ Public Complaints NLP Classification

> An end-to-end NLP pipeline for **automatic department routing** and **priority prediction** of Indian government public complaints using Traditional ML and Transformer-based models.

---

## 📌 Overview

This project tackles two real-world NLP classification tasks on a dataset of 50,000 Indian government Twitter complaints:

| Task | Description | Classes |
|------|-------------|---------|
| **Department Classification** | Route each complaint to the correct government department | 8 departments |
| **Priority Classification** | Assign urgency level (Low → Critical) to each complaint | 4 levels (0–3) |

Both tasks are benchmarked using **Traditional ML** (TF-IDF + classifiers) and **Transformer-based** models (BERT, DistilBERT, RoBERTa).

---

## 📊 Results Summary

### Department Classification (8-class)

| Model | Accuracy | F1 Score | Training Time |
|-------|----------|----------|---------------|
| Logistic Regression | 97.79% | — | 0.71s |
| Naive Bayes | 97.78% | — | 0.08s |
| Linear SVM | 97.79% | — | 2.27s |
| Random Forest | 95.28% | — | 4.88s |
| **DistilBERT** ⭐ | **97.78%** | **97.78%** | 681.9s |
| BERT | 97.77% | 97.77% | 1327.0s |

### Priority Classification (4-class)

| Model | Accuracy | F1 Score | Training Time |
|-------|----------|----------|---------------|
| Logistic Regression | 88.88% | 89.20% | 1.17s |
| Naive Bayes | 87.55% | 87.95% | 0.01s |
| Linear SVM | 88.64% | 88.96% | 1.28s |
| Random Forest | 88.48% | 88.84% | 58.43s |
| **DistilBERT** ⭐ | **89.86%** | **90.21%** | 700.6s |
| BERT | 89.87% | 90.21% | 1342.3s |

> 💡 **Key Finding**: Traditional ML achieves near-identical accuracy to Transformers for Department classification (highly separable classes), while Transformers show clear gains in the harder Priority classification task.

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
│   ├── 📁 department/
│   │   ├── 📓 transformers_department.ipynb       # BERT & DistilBERT – Department
│   │   ├── 📓 roberta_department.ipynb            # RoBERTa – Department
│   │   ├── 📊 final_results.csv
│   │   ├── 📈 bert_accuracy_curve.png
│   │   ├── 📈 distilbert_accuracy_curve.png
│   │   ├── 📈 accuracy_comparison.png
│   │   ├── 📈 f1_comparison.png
│   │   ├── 📈 training_time.png
│   │   ├── 📁 confusion_matrices/                 # bert_cm.png, distilbert_cm.png
│   │   ├── 📁 distilbert/                         # DistilBERT config
│   │   └── 📁 roberta/                            # RoBERTa curves & confusion matrix
│   │
│   └── 📁 priority/
│       ├── 📓 transformers_priority.ipynb         # BERT & DistilBERT – Priority
│       ├── 📓 roberta_priority.ipynb              # RoBERTa – Priority
│       ├── 📊 final_results.csv
│       ├── 📈 bert_accuracy_curve.png
│       ├── 📈 distilbert_accuracy_curve.png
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
├── 📁 Application/                        # Flask web app (GrievAI)
│   ├── 🐍 app.py                          # Main Flask application
│   ├── 🐍 test_grievai.py                 # Test suite
│   ├── 📄 testcase.txt                    # Test cases
│   ├── 📄 requirements.txt               # App-specific dependencies
│   ├── 📁 templates/                      # HTML templates (index, login, dashboard…)
│   ├── 📁 static/css/ & js/              # Frontend assets
│   ├── 📁 database/init_db.py            # DB initialization script
│   └── 📁 models/                         # Model configs (weights gitignored – see below)
│       ├── 📁 department_distilbert/      # config.json, tokenizer_config.json
│       └── 📁 priority_distilbert/        # config.json, tokenizer_config.json
│
├── 📄 preprocessing_eda_summary.txt       # EDA statistics summary
├── 📄 requirements.txt
└── 📄 .gitignore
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

```bash
pip install -r requirements.txt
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
Transformers/Department/nlp-transformer-department.ipynb
Transformers/Priority/nlp-priority-transformers.ipynb
```

### 6. Run the Flask Web App (GrievAI)

The `Application/` folder contains a full Flask web application for real-time complaint classification.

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

# Initialize the database
python database/init_db.py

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

---

## 📈 Key Visualizations

All graphs are saved under `graphs/`, `results/`, `demo_results/`, and `Transformers/*/`:

- Class / Department / Priority distribution plots
- Training & validation accuracy curves per model
- Loss curves (Transformers)
- Confusion matrices for all models
- Cross-model accuracy and F1 comparison bar charts
- Training time comparison

---

## 🔬 Methodology

### Preprocessing
- Removal of URLs, mentions, special characters
- Lowercasing, stopword removal, lemmatization (NLTK)
- TF-IDF vectorization for traditional models
- WordPiece tokenization (max 128 tokens) for Transformers

### Models
- **Traditional**: TF-IDF (max 50K features, bigrams) + sklearn classifiers
- **BERT / DistilBERT**: Fine-tuned for 3 epochs, batch size 32, `AdamW` optimizer, linear LR warmup
- **RoBERTa**: Fine-tuned with same setup for department classification

### Evaluation
- Train / Validation / Test split: **70% / 15% / 15%**
- Metrics: Accuracy, Precision, Recall, F1-Score (weighted), Training Time

---

## 👤 Author

**Amrita Vishwa Vidyapeetham – Sem 6 NLP Project**

---

## 📄 License

This project is for academic/educational purposes.
