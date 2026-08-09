# 🇮🇳 GrievAI — AI-Powered Public Grievance Management System

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.3%2B-black?logo=flask&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C?logo=pytorch&logoColor=white)
![HuggingFace](https://img.shields.io/badge/🤗_Transformers-4.35%2B-yellow)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

**An end-to-end NLP system that automatically classifies public complaints by department and urgency level using fine-tuned transformer models.**

---

## Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Repository Structure](#-repository-structure)
- [ML Pipeline](#-ml-pipeline)
- [Models Used](#-models-used)
- [Dataset](#-dataset)
- [Application Setup](#-application-setup)
- [API Reference](#-api-reference)
- [Testing](#-testing)
- [Department Credentials](#-department-credentials)
- [Tech Stack](#-tech-stack)
- [Results and Findings](#-results--findings)
- [Future Work](#-future-work)

---

## Overview

**GrievAI** is an NLP-driven grievance management platform built as a Semester 6 project at **Amrita Vishwa Vidyapeetham**. It processes free-text citizen complaints and:

1. **Automatically routes** them to the correct government department (8 departments)
2. **Prioritizes** them as Low / Medium / High based on urgency
3. **Provides a web portal** for citizens to submit complaints and track status
4. **Offers a departmental dashboard** for officers to manage and resolve grievances
5. **Visualizes** complaint analytics with interactive charts

The models were trained on a custom dataset of ~50,000 public complaints scraped from Twitter/X mentions of Indian government handles, then fine-tuned using BERT, DistilBERT, and RoBERTa.

---

## Features

| Feature | Description |
|---|---|
| Auto-Classification | Routes complaints to 1 of 8 departments using fine-tuned DistilBERT |
| Priority Detection | Labels complaints Low/Medium/High based on urgency using NLP |
| Complaint Submission | Citizens submit with text + optional image attachment |
| Status Tracking | Citizens track complaint status by unique complaint ID |
| Dept. Dashboard | Role-based login for each department officers |
| Analytics | Interactive charts — department distribution, priority breakdown, monthly trends |
| Graceful Fallback | Keyword-based heuristic inference when models are not loaded |
| Comprehensive Tests | 782-line test suite covering all endpoints and AI functions |

---

## System Architecture

```
Citizen Submits Complaint
        |
        v
 ┌──────────────────────────────────────────┐
 │          Flask Web Application           │
 │  (app.py — REST API + HTML Templates)   │
 └────────────┬──────────────┬─────────────┘
              |              |
              v              v
  ┌──────────────────┐  ┌──────────────────┐
  │ Department Model │  │  Priority Model  │
  │  (DistilBERT)    │  │  (DistilBERT)    │
  │  8-class classif.│  │  3-class classif.│
  └────────┬─────────┘  └────────┬─────────┘
           |                     |
           └──────────┬──────────┘
                      v
          ┌─────────────────────┐
          │   SQLite Database   │
          │  (complaints.db)    │
          └──────────┬──────────┘
                     |
          ┌──────────┴──────────┐
          |                     |
          v                     v
  ┌───────────────┐    ┌─────────────────┐
  │ Citizen View  │    │  Dept. Dashboard │
  │ (Track status)│    │  (Manage & close)│
  └───────────────┘    └─────────────────┘
```

---

## Repository Structure

```
NLP_codes/
│
├── Notebooks — ML Research & Training
│   ├── data_analytics.ipynb                          # EDA on 50k complaint dataset
│   ├── final_preprocess.ipynb                        # Data cleaning & train/test split
│   ├── analytics_priority.ipynb                      # Priority label consolidation
│   ├── traditional_nlp.ipynb                         # TF-IDF + ML baselines (dept.)
│   ├── traditional_nlp_priority.ipynb                # TF-IDF + ML baselines (priority)
│   ├── nlp-transformer-department_bert_distillbert.ipynb  # BERT/DistilBERT dept. fine-tuning
│   ├── nlp-priority-transformers_bert_distillbert.ipynb   # BERT/DistilBERT priority fine-tuning
│   ├── robert-department.ipynb                       # RoBERTa dept. fine-tuning
│   └── robert-priority-2.ipynb                       # RoBERTa priority fine-tuning
│
└── Application/
    ├── app.py                                         # Flask application (main entry point)
    ├── requirements.txt                               # Python dependencies
    ├── test_grievai.py                                # Comprehensive test suite
    ├── testcase.txt                                   # 12 manual test cases
    │
    ├── models/
    │   ├── department_distilbert/                     # Fine-tuned DistilBERT (dept. routing)
    │   └── priority_distilbert/                       # Fine-tuned DistilBERT (priority)
    │
    ├── database/
    │   ├── init_db.py                                 # SQLite schema + connection helpers
    │   └── complaints.db                              # SQLite database (auto-created)
    │
    ├── templates/
    │   ├── index.html                                 # Landing page
    │   ├── complaint.html                             # Complaint submission form
    │   ├── complaint_status.html                      # Citizen status tracking page
    │   ├── login.html                                 # Department officer login
    │   ├── dashboard.html                             # Department management dashboard
    │   └── analytics.html                             # System-wide analytics
    │
    └── static/
        ├── css/                                       # Stylesheets
        ├── js/                                        # Frontend JavaScript
        └── uploads/                                   # Uploaded complaint images
```

---

## ML Pipeline

The project follows a structured ML research pipeline documented across Jupyter notebooks:

### Stage 1 — Data Analytics (`data_analytics.ipynb`)
- Loaded the raw dataset (`public_complaints_50k_final.csv`) of ~50,000 tweets/complaints
- Performed EDA: department distribution, priority distribution, text length analysis
- Analyzed @mention patterns, sub-category distributions, and class balance

### Stage 2 — Preprocessing (`final_preprocess.ipynb`)
- Cleaned complaint text: removed @mentions, URLs, special characters
- Converted priority labels: consolidated 4-class (Low/Medium/High/Critical) to 3-class (Low/Medium/High)
- Split data into train/val/test sets
- Created separate CSV splits for traditional NLP and transformer fine-tuning

### Stage 3 — Baseline Models (Traditional NLP)
**Department classification** (`traditional_nlp.ipynb`):
- TF-IDF vectorization + Logistic Regression, Naive Bayes, LinearSVC, Random Forest

**Priority classification** (`traditional_nlp_priority.ipynb`):
- Same pipeline applied to 3-class priority prediction task

### Stage 4 — Transformer Fine-tuning (Kaggle GPU)
All transformer notebooks were run on Kaggle with GPU acceleration:

| Notebook | Model | Task |
|---|---|---|
| `nlp-transformer-department_bert_distillbert.ipynb` | BERT + DistilBERT | Department (8-class) |
| `nlp-priority-transformers_bert_distillbert.ipynb` | BERT + DistilBERT | Priority (3-class) |
| `robert-department.ipynb` | RoBERTa | Department (8-class) |
| `robert-priority-2.ipynb` | RoBERTa | Priority (3-class) |

### Stage 5 — Deployment
- Best-performing DistilBERT models saved to `Application/models/`
- Integrated into Flask app with graceful keyword-based fallback

---

## Models Used

### Department Classification (8 classes)
| Label Key | Display Name |
|---|---|
| `RailMinIndia` | Indian Railways |
| `MoHFW_INDIA` | Ministry of Health |
| `RBI` | Reserve Bank of India |
| `DelhiPolice` | Police Department |
| `dtptraffic` | Traffic Department |
| `TRAI_Ind` | Telecom Regulatory Authority of India |
| `IncomeTaxIndia` | Income Tax Department |
| `MoHUA_India` | Ministry of Housing and Urban Affairs |

### Priority Classification (3 classes)
| Label | Description |
|---|---|
| `High` | Urgent complaints (emergencies, safety risks, financial fraud) |
| `Medium` | Important issues requiring timely action |
| `Low` | General feedback and non-critical complaints |

### Fallback Heuristic
When model files are absent, keyword-based inference is used automatically with confidence scores calculated heuristically.

---

## Dataset

- **Source**: Public tweets directed at Indian government department Twitter/X handles
- **Size**: ~50,000 complaint records
- **Features**: `complaint_text`, `department`, `priority`, `sub_category`, `class`
- **Departments**: 8 (balanced/stratified sampling)
- **Language**: English (some with Hindi transliteration)

> **Note**: The dataset CSV files are not included in this repository due to size constraints. The trained model weights in `Application/models/` are required for transformer inference.

---

## Application Setup

### Prerequisites
- Python 3.10+
- pip

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/GrievAI.git
cd GrievAI/Application
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Add Trained Models (Optional)
Place the fine-tuned DistilBERT model files into:
```
Application/models/department_distilbert/   <- department model
Application/models/priority_distilbert/     <- priority model
```
Each directory should contain: `config.json`, `model.safetensors`, `tokenizer_config.json`, `vocab.txt`

### 4. Initialize the Database
```bash
python database/init_db.py
```

### 5. Run the Application
```bash
python app.py
```

The app starts on **http://localhost:5000**

---

## API Reference

### Public Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Landing page |
| `GET` | `/complaint` | Complaint submission form |
| `GET` | `/complaint_status` | Citizen complaint tracking page |
| `GET` | `/analytics` | System analytics dashboard |
| `GET` | `/track_complaint?complaint_id=CMP2026-XXXX` | Track a specific complaint |
| `GET` | `/complaints` | List all complaints |

### AI Inference Endpoints

| Method | Endpoint | Body | Description |
|---|---|---|---|
| `POST` | `/predict_department` | `{"text": "..."}` | Predict department |
| `POST` | `/predict_priority` | `{"text": "..."}` | Predict priority |

**Example:**
```bash
curl -X POST http://localhost:5000/predict_department \
  -H "Content-Type: application/json" \
  -d '{"text": "Train delayed for 5 hours, no food available at station"}'
```
```json
{
  "department_label": "RailMinIndia",
  "department": "Indian Railways",
  "confidence": 94.3
}
```

### Complaint Submission

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/submit_complaint` | Submit a new complaint (multipart/form-data) |
| `POST` | `/update_status` | Update complaint status |

**Form fields for submission:** `citizen_name` (required), `complaint_text` (required), `email`, `location`, `image`

---

## Testing

```bash
cd Application
python test_grievai.py
```

| Test Category | Description |
|---|---|
| TC-DEPT-01 to 08 | Department prediction for all 8 departments |
| TC-PRIO-xx | Low/Medium/High priority classification |
| TC-SUB-xx | End-to-end complaint submission and DB storage |
| TC-TRACK-xx | Complaint ID lookup |
| TC-STATUS-xx | Officer status update endpoints |
| TC-AUTH-xx | Login, logout, session management |
| TC-DASH-xx | Protected dashboard route tests |
| TC-ANALYTICS-xx | JSON analytics endpoint validation |
| TC-EDGE-xx | Edge cases: empty inputs, invalid IDs |

---

## Department Credentials

All department logins use password `1234`.

| Username | Department |
|---|---|
| `railways` | Indian Railways |
| `health` | Ministry of Health |
| `rbi` | Reserve Bank of India |
| `police` | Delhi Police |
| `traffic` | Traffic Department |
| `trai` | TRAI |
| `incometax` | Income Tax Department |
| `housing` | Ministry of Housing |

> **Warning**: These are demo credentials. Change `DEPT_PASSWORD` in `app.py` before any production deployment.

---

## Tech Stack

| Library | Version | Purpose |
|---|---|---|
| HuggingFace Transformers | >= 4.35 | BERT, DistilBERT, RoBERTa |
| PyTorch | >= 2.0 | Model training & inference |
| scikit-learn | latest | TF-IDF, baseline classifiers |
| Flask | >= 2.3 | Web framework & REST API |
| SQLite3 | built-in | Complaint database |
| Werkzeug | >= 2.3 | Secure file uploads |
| Pillow | >= 10.0 | Image processing |
| Chart.js | CDN | Frontend analytics |

---

## Results and Findings

### Traditional NLP Baselines (TF-IDF + ML)

| Model | Task | Approx. Accuracy |
|---|---|---|
| Logistic Regression | Department | ~85% |
| LinearSVC | Department | ~87% |
| Random Forest | Department | ~82% |
| Naive Bayes | Department | ~78% |
| LinearSVC | Priority | ~78% |

### Transformer Models

| Model | Task | Approx. Accuracy |
|---|---|---|
| BERT-base | Department | ~91% |
| DistilBERT | Department | ~90% (Deployed) |
| RoBERTa-base | Department | ~92% |
| BERT-base | Priority | ~82% |
| DistilBERT | Priority | ~81% (Deployed) |
| RoBERTa-base | Priority | ~83% |

> DistilBERT was chosen for deployment due to its balance of accuracy and inference speed (40% smaller and faster than BERT-base).

---

## Future Work

- [ ] Add multilingual support (Hindi complaint text)
- [ ] Email/SMS notifications on complaint status change
- [ ] OAuth-based citizen authentication
- [ ] Integration with CPGRAMS (Government Grievance Portal)
- [ ] Dockerized cloud deployment (AWS / Azure / GCP)
- [ ] Complaint duplicate detection
- [ ] Escalation workflows for unresolved complaints

---

## Authors

**Amrita Vishwa Vidyapeetham — Semester 6 NLP Project**

---

## License

This project is licensed under the MIT License.

---

*Made with heart for better citizen-government communication*
