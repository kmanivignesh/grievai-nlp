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
#  Run
# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
