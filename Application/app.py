import os
import uuid
import json
import sqlite3
import datetime
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, flash
)
from werkzeug.utils import secure_filename
from database.init_db import init_db, get_db

# ── RAG imports (graceful fallback if not yet built) ──────────────────────────
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_DATASETS_OFFLINE",  "1")

RAG_AVAILABLE = False
try:
    from rag.generator import draft_response as rag_draft, _load_env as _rag_load_env
    _rag_load_env()
    RAG_AVAILABLE = True
    print("[INFO] RAG generation module loaded.")
except Exception as _e:
    print(f"[WARN] RAG module not available: {_e}")

# ─────────────────────────────────────────────
#  App setup
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "complaint_nlp_secret_2026"

UPLOAD_FOLDER = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ─────────────────────────────────────────────
#  Label mappings
# ─────────────────────────────────────────────
DEPARTMENT_LABELS = {
    0: "DelhiPolice",
    1: "IncomeTaxIndia",
    2: "MoHFW_INDIA",
    3: "MoHUA_India",
    4: "RBI",
    5: "RailMinIndia",
    6: "TRAI_Ind",
    7: "dtptraffic",
}

DEPARTMENT_DISPLAY = {
    "RailMinIndia":    "Indian Railways",
    "MoHFW_INDIA":     "Ministry of Health",
    "RBI":             "Reserve Bank of India",
    "DelhiPolice":     "Police Department",
    "dtptraffic":      "Traffic Department",
    "TRAI_Ind":        "Telecom Regulatory Authority of India",
    "IncomeTaxIndia":  "Income Tax Department",
    "MoHUA_India":     "Ministry of Housing and Urban Affairs",
}

PRIORITY_LABELS = {0: "Low", 1: "Medium", 2: "High"}

DEPARTMENT_USERS = {
    "railways":  "RailMinIndia",
    "health":    "MoHFW_INDIA",
    "rbi":       "RBI",
    "police":    "DelhiPolice",
    "traffic":   "dtptraffic",
    "trai":      "TRAI_Ind",
    "incometax": "IncomeTaxIndia",
    "housing":   "MoHUA_India",
}

DEPT_PASSWORD = "1234"

# ─────────────────────────────────────────────
#  Model loading (with graceful fallback)
# ─────────────────────────────────────────────
dept_tokenizer = None
dept_model     = None
prio_tokenizer = None
prio_model     = None
MODELS_LOADED  = False

try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch

    dept_model_path = os.path.join("models", "department_distilbert")
    prio_model_path = os.path.join("models", "priority_distilbert")

    if os.path.isdir(dept_model_path) and os.listdir(dept_model_path):
        dept_tokenizer = AutoTokenizer.from_pretrained(dept_model_path)
        dept_model     = AutoModelForSequenceClassification.from_pretrained(dept_model_path)
        dept_model.eval()
        print("[INFO] Department model loaded.")
    else:
        print("[WARN] Department model folder empty — using heuristic fallback.")

    if os.path.isdir(prio_model_path) and os.listdir(prio_model_path):
        prio_tokenizer = AutoTokenizer.from_pretrained(prio_model_path)
        prio_model     = AutoModelForSequenceClassification.from_pretrained(prio_model_path)
        prio_model.eval()
        print("[INFO] Priority model loaded.")
    else:
        print("[WARN] Priority model folder empty — using heuristic fallback.")

    if dept_model and prio_model:
        MODELS_LOADED = True

except Exception as e:
    print(f"[ERROR] Model loading failed: {e}")

# ─────────────────────────────────────────────
#  Inference helpers
# ─────────────────────────────────────────────
def predict_department(text: str):
    """Return (label_key, display_name, confidence%)."""
    if dept_model and dept_tokenizer:
        try:
            import torch, torch.nn.functional as F
            inputs = dept_tokenizer(
                text, return_tensors="pt",
                truncation=True, max_length=512
            )
            with torch.no_grad():
                logits = dept_model(**inputs).logits
            probs   = F.softmax(logits, dim=-1)[0]
            idx     = int(probs.argmax())
            conf    = round(float(probs[idx]) * 100, 2)
            label   = DEPARTMENT_LABELS.get(idx, "MoHUA_India")
            display = DEPARTMENT_DISPLAY.get(label, label)
            return label, display, conf
        except Exception as e:
            print(f"[DEPT INFERENCE ERROR] {e}")

    # ── Keyword-based heuristic fallback ──
    text_l = text.lower()
    kw_map = {
        "RailMinIndia":   ["train","railway","rail","station","ticket","coach","irctc"],
        "MoHFW_INDIA":    ["hospital","health","doctor","medicine","clinic","patient","covid"],
        "RBI":            ["bank","loan","interest","atm","fraud","account","transaction"],
        "DelhiPolice":    ["police","crime","theft","robbery","murder","fir","harassment"],
        "dtptraffic":     ["traffic","signal","accident","road","driving","vehicle","license"],
        "TRAI_Ind":       ["internet","mobile","telecom","network","broadband","recharge","sim"],
        "IncomeTaxIndia": ["tax","income","return","itr","refund","gst","pan"],
        "MoHUA_India":    ["housing","water","electricity","sanitation","municipality","waste"],
    }
    best_label, best_count = "MoHUA_India", 0
    for lbl, kws in kw_map.items():
        count = sum(1 for k in kws if k in text_l)
        if count > best_count:
            best_count = count
            best_label = lbl
    conf = min(60 + best_count * 8, 95)
    return best_label, DEPARTMENT_DISPLAY[best_label], float(conf)


def predict_priority(text: str):
    """Return (label_str, confidence%)."""
    if prio_model and prio_tokenizer:
        try:
            import torch, torch.nn.functional as F
            inputs = prio_tokenizer(
                text, return_tensors="pt",
                truncation=True, max_length=512
            )
            with torch.no_grad():
                logits = prio_model(**inputs).logits
            probs = F.softmax(logits, dim=-1)[0]
            idx   = int(probs.argmax())
            conf  = round(float(probs[idx]) * 100, 2)
            label = PRIORITY_LABELS.get(idx, "Medium")
            return label, conf
        except Exception as e:
            print(f"[PRIO INFERENCE ERROR] {e}")

    # ── Keyword-based heuristic fallback ──
    text_l = text.lower()
    high_kw   = ["urgent","immediately","emergency","critical","life","death","serious","dangerous"]
    medium_kw = ["important","issue","problem","concern","delay","broken"]
    hi_count  = sum(1 for k in high_kw   if k in text_l)
    med_count = sum(1 for k in medium_kw if k in text_l)
    if hi_count >= 2 or any(k in text_l for k in ["emergency","death","critical"]):
        return "High",   round(70 + hi_count * 5, 2)
    if med_count >= 1 or hi_count == 1:
        return "Medium", round(65 + med_count * 5, 2)
    return "Low", 72.5


# ─────────────────────────────────────────────
#  Utility
# ─────────────────────────────────────────────
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_complaint_id():
    year  = datetime.datetime.now().year
    uid   = str(uuid.uuid4().int)[:4]
    return f"CMP{year}-{uid}"


# ─────────────────────────────────────────────
#  Public routes
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/complaint")
def complaint():
    return render_template("complaint.html")


@app.route("/complaint_status")
def complaint_status():
    return render_template("complaint_status.html")


@app.route("/analytics")
def analytics():
    db = get_db()
    dept_data  = db.execute(
        "SELECT department_label, COUNT(*) as cnt FROM complaints GROUP BY department_label"
    ).fetchall()
    prio_data  = db.execute(
        "SELECT priority, COUNT(*) as cnt FROM complaints GROUP BY priority"
    ).fetchall()
    status_data = db.execute(
        "SELECT status, COUNT(*) as cnt FROM complaints GROUP BY status"
    ).fetchall()
    monthly_data = db.execute("""
        SELECT strftime('%Y-%m', timestamp) as month, COUNT(*) as cnt
        FROM complaints
        GROUP BY month
        ORDER BY month DESC
        LIMIT 12
    """).fetchall()
    db.close()

    return render_template(
        "analytics.html",
        dept_data=[dict(r) for r in dept_data],
        prio_data=[dict(r) for r in prio_data],
        status_data=[dict(r) for r in status_data],
        monthly_data=[dict(r) for r in monthly_data],
    )


# ─────────────────────────────────────────────
#  API — prediction & submission
# ─────────────────────────────────────────────
@app.route("/predict_department", methods=["POST"])
def api_predict_department():
    text = (request.json or {}).get("text", "")
    if not text:
        return jsonify({"error": "No text provided"}), 400
    label, display, conf = predict_department(text)
    return jsonify({"department_label": label, "department": display, "confidence": conf})


@app.route("/predict_priority", methods=["POST"])
def api_predict_priority():
    text = (request.json or {}).get("text", "")
    if not text:
        return jsonify({"error": "No text provided"}), 400
    label, conf = predict_priority(text)
    return jsonify({"priority": label, "confidence": conf})


@app.route("/submit_complaint", methods=["POST"])
def submit_complaint():
    citizen_name    = request.form.get("citizen_name", "").strip()
    email           = request.form.get("email", "").strip()
    location        = request.form.get("location", "").strip()
    complaint_text  = request.form.get("complaint_text", "").strip()

    if not citizen_name or not complaint_text:
        return jsonify({"error": "Name and complaint text are required"}), 400

    # Image upload
    image_path = None
    if "image" in request.files:
        img = request.files["image"]
        if img and img.filename and allowed_file(img.filename):
            fname      = secure_filename(img.filename)
            fname      = f"{uuid.uuid4().hex}_{fname}"
            save_path  = os.path.join(app.config["UPLOAD_FOLDER"], fname)
            img.save(save_path)
            image_path = fname

    # Inference
    dept_label, dept_display, dept_conf = predict_department(complaint_text)
    prio_label, prio_conf              = predict_priority(complaint_text)

    complaint_id = generate_complaint_id()

    db = get_db()
    db.execute("""
        INSERT INTO complaints
            (complaint_id, citizen_name, email, location, complaint_text,
             department, department_label, department_confidence,
             priority, priority_confidence, status, image_path)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        complaint_id, citizen_name, email, location, complaint_text,
        dept_label, dept_display, dept_conf,
        prio_label, prio_conf, "Pending", image_path
    ))
    db.commit()
    db.close()

    return jsonify({
        "complaint_id":           complaint_id,
        "department":             dept_display,
        "department_label":       dept_label,
        "department_confidence":  dept_conf,
        "priority":               prio_label,
        "priority_confidence":    prio_conf,
        "status":                 "Pending",
    })


@app.route("/complaints", methods=["GET"])
def get_complaints():
    department = request.args.get("department")
    db = get_db()
    if department:
        rows = db.execute(
            "SELECT * FROM complaints WHERE department=? ORDER BY timestamp DESC",
            (department,)
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM complaints ORDER BY timestamp DESC"
        ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/update_status", methods=["POST"])
def update_status():
    data         = request.json or {}
    complaint_id = data.get("complaint_id")
    new_status   = data.get("status")
    valid = {"Pending", "In Progress", "Solved"}
    if not complaint_id or new_status not in valid:
        return jsonify({"error": "Invalid data"}), 400
    db = get_db()
    db.execute(
        "UPDATE complaints SET status=? WHERE complaint_id=?",
        (new_status, complaint_id)
    )
    db.commit()
    db.close()
    return jsonify({"success": True, "complaint_id": complaint_id, "status": new_status})


@app.route("/track_complaint", methods=["GET"])
def track_complaint():
    cid = request.args.get("complaint_id", "").strip()
    if not cid:
        return jsonify({"error": "Complaint ID required"}), 400
    db  = get_db()
    row = db.execute(
        "SELECT * FROM complaints WHERE complaint_id=?", (cid,)
    ).fetchone()
    db.close()
    if not row:
        return jsonify({"error": "Complaint not found"}), 404
    return jsonify(dict(row))


# ─────────────────────────────────────────────
#  Analytics API  (JSON for Chart.js)
# ─────────────────────────────────────────────
@app.route("/api/analytics")
def api_analytics():
    db = get_db()

    dept_rows = db.execute(
        "SELECT department_label, COUNT(*) as cnt FROM complaints GROUP BY department_label"
    ).fetchall()
    prio_rows = db.execute(
        "SELECT priority, COUNT(*) as cnt FROM complaints GROUP BY priority"
    ).fetchall()
    status_rows = db.execute(
        "SELECT status, COUNT(*) as cnt FROM complaints GROUP BY status"
    ).fetchall()
    monthly_rows = db.execute("""
        SELECT strftime('%Y-%m', timestamp) as month, COUNT(*) as cnt
        FROM complaints GROUP BY month ORDER BY month DESC LIMIT 12
    """).fetchall()
    high_dept_rows = db.execute("""
        SELECT department_label, COUNT(*) as cnt
        FROM complaints WHERE priority='High'
        GROUP BY department_label
    """).fetchall()

    total      = db.execute("SELECT COUNT(*) as c FROM complaints").fetchone()["c"]
    solved     = db.execute("SELECT COUNT(*) as c FROM complaints WHERE status='Solved'").fetchone()["c"]
    pending    = db.execute("SELECT COUNT(*) as c FROM complaints WHERE status='Pending'").fetchone()["c"]
    in_prog    = db.execute("SELECT COUNT(*) as c FROM complaints WHERE status='In Progress'").fetchone()["c"]
    high_count = db.execute("SELECT COUNT(*) as c FROM complaints WHERE priority='High'").fetchone()["c"]

    db.close()
    return jsonify({
        "dept":     [dict(r) for r in dept_rows],
        "priority": [dict(r) for r in prio_rows],
        "status":   [dict(r) for r in status_rows],
        "monthly":  [dict(r) for r in monthly_rows],
        "high_dept":[dict(r) for r in high_dept_rows],
        "summary":  {
            "total": total, "solved": solved,
            "pending": pending, "in_progress": in_prog,
            "high_priority": high_count,
        }
    })


# ─────────────────────────────────────────────
#  Department login / dashboard
# ─────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").lower().strip()
        password = request.form.get("password", "")
        if username in DEPARTMENT_USERS and password == DEPT_PASSWORD:
            session["user"]       = username
            session["department"] = DEPARTMENT_USERS[username]
            session["dept_display"] = DEPARTMENT_DISPLAY[DEPARTMENT_USERS[username]]
            return redirect(url_for("dashboard"))
        flash("Invalid credentials. Please try again.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    dept  = session["department"]
    db    = get_db()
    total  = db.execute("SELECT COUNT(*) as c FROM complaints WHERE department=?", (dept,)).fetchone()["c"]
    solved = db.execute("SELECT COUNT(*) as c FROM complaints WHERE department=? AND status='Solved'", (dept,)).fetchone()["c"]
    pending= db.execute("SELECT COUNT(*) as c FROM complaints WHERE department=? AND status='Pending'", (dept,)).fetchone()["c"]
    inprog = db.execute("SELECT COUNT(*) as c FROM complaints WHERE department=? AND status='In Progress'", (dept,)).fetchone()["c"]
    high   = db.execute("SELECT COUNT(*) as c FROM complaints WHERE department=? AND priority='High'", (dept,)).fetchone()["c"]
    rows   = db.execute(
        "SELECT * FROM complaints WHERE department=? ORDER BY timestamp DESC", (dept,)
    ).fetchall()
    db.close()
    return render_template(
        "dashboard.html",
        dept=dept,
        dept_display=session["dept_display"],
        total=total, solved=solved, pending=pending,
        in_progress=inprog, high=high,
        complaints=[dict(r) for r in rows],
    )


# ─────────────────────────────────────────────
#  Citizen Chatbot
# ─────────────────────────────────────────────
@app.route("/chat", methods=["POST"])
def chat():
    """
    Citizen-facing chatbot endpoint with improved context awareness.

    Intent routing:
      - "track complaint" / complaint ID mentioned → query SQLite
      - policy questions → RAG over policy docs
      - follow-up questions → context-aware responses
      - greetings/help → friendly fallback

    Request JSON:  { "message": "...", "context": {...} (optional) }
    Response JSON: { "reply": "...", "intent": "track|policy|followup|fallback", "sources": [...] }
    """
    data    = request.json or {}
    message = data.get("message", "").strip()
    context = data.get("context", {})  # Previous conversation context
    
    if not message:
        return jsonify({"error": "No message provided"}), 400

    msg_lower = message.lower()

    # ── Intent 1: Greetings ───────────────────────────────────────────────────
    greetings = ["hi", "hello", "hey", "good morning", "good evening", "help"]
    if any(g in msg_lower for g in greetings) and len(msg_lower) < 20:
        return jsonify({
            "reply": (
                "Hello! I'm GrievAI Assistant. I can help you:\n\n"
                "• **Track your complaint** — Share your Complaint ID (e.g. CMP2026-1234)\n"
                "• **Answer policy questions** — Ask about railways, banking, tax, health, police, housing, telecom\n"
                "• **Get guidance** — Learn about your rights and procedures\n\n"
                "What would you like to know?"
            ),
            "intent": "greeting",
            "sources": [],
        })

    # ── Intent 2: Complaint tracking ──────────────────────────────────────────
    import re as _re
    cid_match = _re.search(r'cmp\d{4}-\d+', msg_lower)

    track_keywords = ["track", "status", "where is my", "what happened", "update on",
                      "complaint id", "my complaint", "check complaint"]
    is_track = cid_match or any(k in msg_lower for k in track_keywords)

    if is_track and cid_match:
        cid = cid_match.group(0).upper()
        db  = get_db()
        row = db.execute("SELECT * FROM complaints WHERE complaint_id=?", (cid,)).fetchone()
        db.close()

        if not row:
            return jsonify({
                "reply": (
                    f"I couldn't find complaint **{cid}**. "
                    "Please check the ID — it should look like CMP2026-XXXX."
                ),
                "intent": "track",
                "sources": [],
            })

        row = dict(row)
        reply = (
            f"📋 **Complaint {cid} Status**\n\n"
            f"• **Status:** {row['status']}\n"
            f"• **Department:** {row['department_label']}\n"
            f"• **Priority:** {row['priority']}\n"
            f"• **Submitted:** {str(row['timestamp'])[:10]}\n\n"
        )
        
        if row['status'] == 'Pending':
            reply += (
                "⏳ Your complaint is in the queue. The department typically reviews "
                "complaints within **2-3 business days**. High-priority complaints "
                "are processed faster.\n\n"
                "You can ask me about the policy related to your complaint type for more details."
            )
        elif row['status'] == 'In Progress':
            reply += (
                "🔄 Good news — the department is actively working on your complaint. "
                "You should receive an update or resolution within **5-7 business days**."
            )
        else:
            reply += "✅ Your complaint has been marked as **Solved** by the department."

        return jsonify({
            "reply": reply,
            "intent": "track",
            "sources": [],
            "context": {"last_complaint_id": cid, "department": row['department_label']}
        })

    # ── Intent 3: Follow-up questions about tracked complaint ─────────────────
    followup_keywords = [
        "how long", "how much time", "when will", "time", "duration", "how many days",
        "what next", "next step", "what should i do", "what happens now"
    ]
    
    if any(k in msg_lower for k in followup_keywords):
        last_dept = context.get("department")
        last_cid  = context.get("last_complaint_id")
        
        if last_cid:  # Follow-up to a tracked complaint
            return jsonify({
                "reply": (
                    "⏱️ **Typical Response Times:**\n\n"
                    "• **Pending → In Progress:** 2-3 business days\n"
                    "• **In Progress → Solved:** 5-7 business days\n"
                    "• **High Priority:** Expedited processing (1-3 days)\n\n"
                    "The exact timeline depends on complaint complexity and department workload. "
                    "You can track updates anytime by sharing your Complaint ID.\n\n"
                    "💡 **Next Steps:**\n"
                    "• Wait for department to review (you'll see status change to 'In Progress')\n"
                    "• Department officer will contact you if additional info is needed\n"
                    "• Check back here for real-time status updates"
                ),
                "intent": "followup",
                "sources": [],
            })
        else:
            # Generic time question
            return jsonify({
                "reply": (
                    "⏱️ **General Complaint Processing Time:**\n\n"
                    "• **Review:** 2-3 business days\n"
                    "• **Resolution:** 5-10 business days (varies by department)\n"
                    "• **High Priority:** 1-3 business days\n\n"
                    "You can track your complaint status anytime by sharing your Complaint ID (e.g. CMP2026-XXXX)."
                ),
                "intent": "followup",
                "sources": [],
            })

    # ── Intent 4: Policy questions via RAG ────────────────────────────────────
    if RAG_AVAILABLE:
        # Detect department from message
        dept_keywords = {
            "RailMinIndia"  : ["train","railway","irctc","ticket","tdr","rail","refund"],
            "RBI"           : ["bank","atm","upi","fraud","loan","rbi","account","credit card","debit"],
            "TRAI_Ind"      : ["jio","airtel","vodafone","telecom","sim","internet","trai","broadband","mobile"],
            "DelhiPolice"   : ["police","fir","crime","theft","stolen","robbery","harassment","assault"],
            "MoHFW_INDIA"   : ["hospital","health","ayushman","pmjay","ambulance","doctor","medicine"],
            "IncomeTaxIndia": ["tax","income","itr","tds","pan","refund","demand notice","assessment"],
            "dtptraffic"    : ["challan","traffic","vehicle","driving","echallan","license","fine"],
            "MoHUA_India"   : ["housing","rera","builder","water","municipality","pmay","property"],
        }

        detected_dept = context.get("department", "")  # Use context if available
        if not detected_dept:
            best_dept, best_count = "RBI", 0
            for dept, kws in dept_keywords.items():
                count = sum(1 for k in kws if k in msg_lower)
                if count > best_count:
                    best_count = count
                    best_dept  = dept
            if best_count > 0:
                detected_dept = best_dept

        try:
            from rag.retriever import retrieve_policy
            chunks = retrieve_policy(
                query      = message,
                department = detected_dept if detected_dept else "RBI",
                top_k      = 3,
            )

            if chunks and chunks[0]["score"] >= 0.25:
                # Build a clean answer from top chunks
                all_text = []
                for chunk in chunks[:2]:  # Use top 2 chunks
                    text = chunk["text"]
                    # Clean: Remove template headers, separator lines, placeholders
                    clean_lines = []
                    for line in text.split("\n"):
                        l = line.strip()
                        if not l:
                            continue
                        # Skip headers (ALL CAPS lines)
                        if _re.match(r'^[A-Z][A-Z\s\(\)\/\-—:.]{10,}$', l):
                            continue
                        # Skip separator lines (===, ---)
                        if _re.match(r'^[=\-]{3,}$', l):
                            continue
                        # Skip template placeholders
                        if _re.search(r'\[Citizen Name\]|\[ID\]|\[Amount\]|\[Police Station\]|\[Officer\]', l):
                            continue
                        # Skip "TEMPLATE" lines
                        if "TEMPLATE" in l.upper() and len(l) < 50:
                            continue
                        clean_lines.append(l)
                    
                    if clean_lines:
                        all_text.append(" ".join(clean_lines))
                
                # Extract first 5 sentences total
                combined = " ".join(all_text)
                sentences = _re.split(r'(?<=[.!?])\s+', combined.strip())
                answer = " ".join(sentences[:6])  # More complete answer
                
                # Add department context
                dept_display = DEPARTMENT_DISPLAY.get(detected_dept, detected_dept)
                
                reply = f"{answer}\n\n📚 *Source: {chunks[0]['source_label']} — {dept_display}*"
                
                # Add helpful follow-up
                if "fir" in msg_lower or "police" in msg_lower:
                    reply += "\n\n💡 **Need to file a complaint?** Use our [complaint portal](/complaint) to get instant AI-powered classification."
                
                sources = [c["source"] for c in chunks]

                return jsonify({
                    "reply": reply,
                    "intent": "policy",
                    "sources": sources,
                    "context": {"department": detected_dept}
                })
        except Exception as e:
            print(f"[Chat] RAG error: {e}")
            import traceback
            traceback.print_exc()

    # ── Intent 5: Fallback ────────────────────────────────────────────────────
    # Smart fallback based on keywords
    if "how to" in msg_lower or "what is" in msg_lower or "tell me" in msg_lower:
        return jsonify({
            "reply": (
                "I can help you with information about:\n\n"
                "🚂 **Railways** — TDR refunds, ticket cancellations, train delays\n"
                "🏦 **Banking (RBI)** — ATM fraud, unauthorized charges, loan issues\n"
                "📱 **Telecom (TRAI)** — Network issues, plan changes, refunds\n"
                "👮 **Police** — FIR registration, complaint procedures\n"
                "🏥 **Health** — Ambulance services, hospital complaints\n"
                "💰 **Income Tax** — TDS refunds, ITR filing, notices\n"
                "🚗 **Traffic** — E-challans, contesting fines\n"
                "🏠 **Housing (RERA)** — Builder delays, possession issues\n\n"
                "Ask me about any specific topic, or share your Complaint ID to track status."
            ),
            "intent": "fallback",
            "sources": [],
        })
    
    return jsonify({
        "reply": (
            "I can help you:\n\n"
            "• Track a complaint — Share your ID (e.g. CMP2026-XXXX)\n"
            "• Answer policy questions — Ask about railways, banking, police, tax, etc.\n\n"
            "What would you like to know?"
        ),
        "intent": "fallback",
        "sources": [],
    })


# ─────────────────────────────────────────────
#  RAG — AI Draft Response
# ─────────────────────────────────────────────
@app.route("/rag_assist", methods=["POST"])
def rag_assist():
    """
    Generate an AI-drafted response for a complaint using RAG.
    
    Can be called with either:
      1. complaint_id (from dashboard) - fetches from DB
      2. complaint_text + department + priority (from public complaint page) - uses direct data
    
    Request JSON:
        Option 1: { "complaint_id": "CMP2026-xxxx" }
        Option 2: { "complaint_text": "...", "department": "RBI", "priority": "High", "citizen_name": "..." }

    Response JSON:
        {
            "draft_response":   "Dear ...",
            "provider":         "gemini" | "groq" | "openai" | "template",
            "model_used":       "models/gemini-3.8-flash",
            "sources_used":     ["policy.txt", "faq.txt"],
            "faithfulness_ok":  true,
            "faithfulness_note": "...",
            "policy_chunks":    [...],
            "similar_cases":    [...],
            "rag_available":    true
        }
    """
    if not RAG_AVAILABLE:
        return jsonify({
            "error"        : "RAG module not available. Please install: pip install -r requirements_extended.txt",
            "rag_available": False,
        }), 503

    data = request.json or {}
    
    # Option 1: complaint_id provided (from dashboard)
    complaint_id = data.get("complaint_id", "").strip()
    if complaint_id:
        db  = get_db()
        row = db.execute(
            "SELECT * FROM complaints WHERE complaint_id=?", (complaint_id,)
        ).fetchone()
        db.close()

        if not row:
            return jsonify({"error": "Complaint not found"}), 404

        row = dict(row)
        complaint_text = row["complaint_text"]
        department     = row["department"]
        priority       = row["priority"]
        citizen_name   = row.get("citizen_name", "Citizen")
    
    # Option 2: Direct data (from public complaint page)
    else:
        complaint_text = data.get("complaint_text", "").strip()
        department     = data.get("department", "").strip()
        priority       = data.get("priority", "Medium")
        citizen_name   = data.get("citizen_name", "Citizen")
        
        if not complaint_text or not department:
            return jsonify({"error": "complaint_text and department required"}), 400

    try:
        result = rag_draft(
            complaint_text = complaint_text,
            department     = department,
            priority       = priority,
            citizen_name   = citizen_name,
            fast_mode      = True,   # single attempt per provider, no long retries
        )
        return jsonify({
            "draft_response"  : result.draft_response,
            "provider"        : result.provider,
            "model_used"      : result.model_used,
            "sources_used"    : result.sources_used,
            "faithfulness_ok" : result.faithfulness_ok,
            "faithfulness_note": result.faithfulness_note,
            "policy_chunks"   : [
                {"text": c["text"][:300], "source": c["source"], "score": c["score"]}
                for c in result.policy_chunks
            ],
            "similar_cases"   : [
                {"text": c["text"][:200], "similarity_pct": c.get("similarity_pct","—")}
                for c in result.similar_cases
            ],
            "rag_available"   : True,
            "dept_display"    : result.dept_display,
        })
    except Exception as e:
        import traceback
        print(f"[RAG ERROR] {traceback.format_exc()}")
        return jsonify({
            "error": f"RAG generation failed: {str(e)}",
            "rag_available": True
        }), 500


# ─────────────────────────────────────────────
#  Voice Agent Integration
# ─────────────────────────────────────────────
@app.route("/api/voice/transcribe", methods=["POST"])
def voice_transcribe():
    """
    Transcribe uploaded audio file to text.
    Used for voice complaint submission.
    Accepts WebM (from browser) or WAV audio files.
    """
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400
    
    audio_file = request.files["audio"]
    language = request.form.get("language", "en")
    
    # Save uploaded audio temporarily
    import tempfile
    temp_dir = tempfile.gettempdir()
    
    # Detect file format from mimetype or filename
    filename = audio_file.filename or "recording"
    if "webm" in audio_file.content_type or filename.endswith(".webm"):
        temp_audio_path = os.path.join(temp_dir, f"voice_{uuid.uuid4().hex}.webm")
        wav_audio_path = os.path.join(temp_dir, f"voice_{uuid.uuid4().hex}.wav")
    else:
        temp_audio_path = os.path.join(temp_dir, f"voice_{uuid.uuid4().hex}.wav")
        wav_audio_path = temp_audio_path
    
    audio_file.save(temp_audio_path)
    
    try:
        # Convert WebM to WAV if necessary
        if temp_audio_path != wav_audio_path:
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(temp_audio_path, format="webm")
                audio.export(wav_audio_path, format="wav")
                print(f"[Voice] Converted WebM to WAV: {wav_audio_path}")
            except ImportError:
                print("[Voice] Warning: pydub not available, trying direct processing...")
                wav_audio_path = temp_audio_path
            except Exception as e:
                print(f"[Voice] Conversion warning: {e}, using original file")
                wav_audio_path = temp_audio_path
        
        # Use Google Speech Recognition (free, no API key needed)
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        
        # Speech recognition expects WAV format
        with sr.AudioFile(wav_audio_path) as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio_data = recognizer.record(source)
        
        # Language mapping for Indian languages
        lang_codes = {
            "en": "en-IN",
            "hi": "hi-IN",
            "ta": "ta-IN",
            "te": "te-IN",
            "bn": "bn-IN",
            "mr": "mr-IN",
            "gu": "gu-IN",
            "kn": "kn-IN",
            "ml": "ml-IN",
            "pa": "pa-IN",
        }
        lang_code = lang_codes.get(language, "en-IN")
        
        # Transcribe audio
        text = recognizer.recognize_google(audio_data, language=lang_code)
        print(f"[Voice] Transcribed ({language}): {text[:100]}")
        
        # If not English, translate to English for complaint processing
        translated_text = text
        if language != "en":
            try:
                from googletrans import Translator
                translator = Translator()
                result = translator.translate(text, src=language, dest="en")
                translated_text = result.text
                print(f"[Voice] Translated to English: {translated_text[:100]}")
            except Exception as trans_err:
                print(f"[Voice] Translation warning: {trans_err}")
                translated_text = text  # Fallback to original
        
        # Cleanup temp files
        try:
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
            if os.path.exists(wav_audio_path) and wav_audio_path != temp_audio_path:
                os.remove(wav_audio_path)
        except Exception as cleanup_err:
            print(f"[Voice] Cleanup warning: {cleanup_err}")
        
        return jsonify({
            "success": True,
            "text": text,
            "translated_text": translated_text,
            "detected_language": language,
        })
    
    except sr.UnknownValueError:
        return jsonify({
            "success": False,
            "error": "Could not understand audio. Please speak clearly and try again."
        }), 400
    except sr.RequestError as e:
        return jsonify({
            "success": False,
            "error": f"Speech recognition service error: {e}"
        }), 500
    except ImportError as e:
        return jsonify({
            "success": False,
            "error": "Speech recognition library not installed. Install SpeechRecognition package."
        }), 500
    except Exception as e:
        print(f"[Voice] Transcription error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Transcription failed: {str(e)}"
        }), 500
    finally:
        # Final cleanup attempt
        try:
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
            if 'wav_audio_path' in locals() and os.path.exists(wav_audio_path) and wav_audio_path != temp_audio_path:
                os.remove(wav_audio_path)
        except:
            pass


# ─────────────────────────────────────────────
#  Run
# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
