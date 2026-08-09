# -*- coding: utf-8 -*-
"""
test_grievai.py — Comprehensive Test Suite for GrievAI Application
Run with: python test_grievai.py
"""

import unittest
import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import app, predict_department, predict_priority, generate_complaint_id
from database.init_db import init_db, get_db

# ─────────────────────────────────────────────────────────────
#  Helper
# ─────────────────────────────────────────────────────────────
def get_client():
    app.config["TESTING"]       = True
    app.config["WTF_CSRF_ENABLED"] = False
    return app.test_client()


# ═════════════════════════════════════════════════════════════
#  1. AI MODEL INFERENCE TESTS
# ═════════════════════════════════════════════════════════════
class TestDepartmentPrediction(unittest.TestCase):
    """TC-DEPT-xx: Test department classification model"""

    # ── TC-DEPT-01 ──
    def test_railway_complaint(self):
        """TC-DEPT-01: Railway-related complaint → Indian Railways"""
        text = "IRCTC train ticket cancelled without refund. Railway coach is dirty, no water in train. Station platform facilities are terrible."
        label, display, conf = predict_department(text)
        self.assertIn("Rail", label, "Expected Railway label")
        self.assertGreater(conf, 50.0, "Confidence must be > 50%")
        print(f"  TC-DEPT-01 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-02 ──
    def test_health_complaint(self):
        """TC-DEPT-02: Health-related complaint → Ministry of Health"""
        text = "Government hospital has no medicines. Doctor absent. Patient admitted but no medical treatment available. Health clinic closed."
        label, display, conf = predict_department(text)
        self.assertIn("MoHFW", label, "Expected Health label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-02 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-03 ──
    def test_bank_fraud_complaint(self):
        """TC-DEPT-03: Banking fraud complaint → RBI"""
        text = "Unauthorized bank transaction from my savings account. ATM fraud detected. Bank loan interest overcharged. RBI complaint regarding banking service."
        label, display, conf = predict_department(text)
        self.assertIn("RBI", label, "Expected RBI label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-03 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-04 ──
    def test_police_complaint(self):
        """TC-DEPT-04: Crime complaint → Delhi Police"""
        text = "Robbery and theft at my house. Please register FIR with Delhi Police. Crime harassment by neighbors. Murder attempt reported."
        label, display, conf = predict_department(text)
        self.assertIn("Police", label, "Expected Police label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-04 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-05 ──
    def test_traffic_complaint(self):
        """TC-DEPT-05: Traffic complaint → Traffic Department"""
        text = "Traffic signal broken on highway. Road accident due to wrong driving. Vehicle challan wrongly issued. Driving license renewal problem at RTO."
        label, display, conf = predict_department(text)
        self.assertIn("traffic", label.lower(), "Expected Traffic label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-05 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-06 ──
    def test_telecom_complaint(self):
        """TC-DEPT-06: Internet/mobile complaint → TRAI"""
        text = "Mobile internet not working since 5 days. SIM card deactivated. Broadband connection disrupted. Telecom operator not responding. Network signal very poor."
        label, display, conf = predict_department(text)
        self.assertIn("TRAI", label, "Expected TRAI label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-06 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-07 ──
    def test_tax_complaint(self):
        """TC-DEPT-07: Tax-related complaint → Income Tax"""
        text = "Income tax refund not received for 6 months. ITR filing rejected. PAN card not linked. GST return error. Income tax department not responding."
        label, display, conf = predict_department(text)
        self.assertIn("IncomeTax", label, "Expected IncomeTax label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-07 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-08 ──
    def test_housing_complaint(self):
        """TC-DEPT-08: Housing/sanitation complaint → Ministry of Housing"""
        text = "No water supply in our housing colony for 10 days. Sewage overflow on street. Electricity disruption. Municipality not cleaning waste. Sanitation poor."
        label, display, conf = predict_department(text)
        self.assertIn("MoHUA", label, "Expected Housing label")
        self.assertGreater(conf, 50.0)
        print(f"  TC-DEPT-08 PASS -> {display} ({conf:.1f}%)")

    # ── TC-DEPT-09 ──
    def test_returns_three_values(self):
        """TC-DEPT-09: predict_department() always returns 3 values"""
        result = predict_department("Some generic complaint")
        self.assertEqual(len(result), 3)
        label, display, conf = result
        self.assertIsInstance(label,   str)
        self.assertIsInstance(display, str)
        self.assertIsInstance(conf,    float)
        print(f"  TC-DEPT-09 PASS → returns (str, str, float)")

    # ── TC-DEPT-10 ──
    def test_confidence_range(self):
        """TC-DEPT-10: Confidence score is always 0–100"""
        for text in ["railway complaint", "tax refund issue", "water pipe broken"]:
            _, _, conf = predict_department(text)
            self.assertGreaterEqual(conf, 0.0,   "Confidence must be >= 0")
            self.assertLessEqual(conf,    100.0, "Confidence must be <= 100")
        print("  TC-DEPT-10 PASS → confidence always in [0, 100]")


class TestPriorityPrediction(unittest.TestCase):
    """TC-PRIO-xx: Test priority classification model"""

    # ── TC-PRIO-01 ──
    def test_high_priority_emergency(self):
        """TC-PRIO-01: Emergency text → High priority"""
        text = "This is an urgent life-threatening emergency. Someone is critically injured and dying."
        label, conf = predict_priority(text)
        self.assertEqual(label, "High", f"Expected High, got {label}")
        self.assertGreater(conf, 50.0)
        print(f"  TC-PRIO-01 PASS → {label} ({conf:.1f}%)")

    # ── TC-PRIO-02 ──
    def test_medium_priority_issue(self):
        """TC-PRIO-02: General problem text → Medium priority"""
        text = "There is an important issue with the broken road causing delays and problems."
        label, conf = predict_priority(text)
        self.assertIn(label, ["Medium", "High"], "Expected Medium or High")
        print(f"  TC-PRIO-02 PASS → {label} ({conf:.1f}%)")

    # ── TC-PRIO-03 ──
    def test_low_priority_feedback(self):
        """TC-PRIO-03: Routine feedback text → Low priority"""
        text = "I would like to suggest that the park bench near Gate 3 could use a fresh coat of paint."
        label, conf = predict_priority(text)
        self.assertIn(label, ["Low", "Medium"], "Expected Low or Medium")
        print(f"  TC-PRIO-03 PASS → {label} ({conf:.1f}%)")

    # ── TC-PRIO-04 ──
    def test_returns_two_values(self):
        """TC-PRIO-04: predict_priority() always returns 2 values"""
        result = predict_priority("Some complaint text")
        self.assertEqual(len(result), 2)
        label, conf = result
        self.assertIn(label, ["Low", "Medium", "High"])
        self.assertIsInstance(conf, float)
        print(f"  TC-PRIO-04 PASS → returns (str, float)")

    # ── TC-PRIO-05 ──
    def test_valid_label_values(self):
        """TC-PRIO-05: Priority label is always Low / Medium / High"""
        texts = [
            "My internet is slow.",
            "Emergency! Fire in the building!",
            "Minor issue with road markings.",
        ]
        for text in texts:
            label, _ = predict_priority(text)
            self.assertIn(label, ["Low", "Medium", "High"],
                          f"Invalid label '{label}' for: {text[:40]}")
        print("  TC-PRIO-05 PASS → all labels valid (Low/Medium/High)")


# ═════════════════════════════════════════════════════════════
#  2. FLASK API TESTS
# ═════════════════════════════════════════════════════════════
class TestPredictAPIs(unittest.TestCase):
    """TC-API-xx: Test prediction API endpoints"""

    def setUp(self):
        self.client = get_client()

    # ── TC-API-01 ──
    def test_predict_department_api(self):
        """TC-API-01: POST /predict_department returns JSON with department + confidence"""
        res = self.client.post(
            "/predict_department",
            data=json.dumps({"text": "My train ticket was cancelled without refund."}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("department",  data)
        self.assertIn("confidence",  data)
        self.assertIsInstance(data["confidence"], float)
        print(f"  TC-API-01 PASS → dept={data['department']} conf={data['confidence']:.1f}%")

    # ── TC-API-02 ──
    def test_predict_priority_api(self):
        """TC-API-02: POST /predict_priority returns JSON with priority + confidence"""
        res = self.client.post(
            "/predict_priority",
            data=json.dumps({"text": "Urgent! Hospital has no oxygen cylinders."}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("priority",   data)
        self.assertIn("confidence", data)
        self.assertIn(data["priority"], ["Low", "Medium", "High"])
        print(f"  TC-API-02 PASS → priority={data['priority']} conf={data['confidence']:.1f}%")

    # ── TC-API-03 ──
    def test_predict_department_empty_text(self):
        """TC-API-03: POST /predict_department with empty text → 400 error"""
        res = self.client.post(
            "/predict_department",
            data=json.dumps({"text": ""}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        data = json.loads(res.data)
        self.assertIn("error", data)
        print(f"  TC-API-03 PASS → 400 error: {data['error']}")

    # ── TC-API-04 ──
    def test_predict_priority_empty_text(self):
        """TC-API-04: POST /predict_priority with empty text → 400 error"""
        res = self.client.post(
            "/predict_priority",
            data=json.dumps({"text": ""}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        print("  TC-API-04 PASS → 400 on empty text")

    # ── TC-API-05 ──
    def test_analytics_api(self):
        """TC-API-05: GET /api/analytics returns structured JSON"""
        res = self.client.get("/api/analytics")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        for key in ["dept", "priority", "status", "monthly", "high_dept", "summary"]:
            self.assertIn(key, data, f"Missing key: {key}")
        summary_keys = ["total", "solved", "pending", "in_progress", "high_priority"]
        for key in summary_keys:
            self.assertIn(key, data["summary"], f"Missing summary key: {key}")
        print(f"  TC-API-05 PASS → analytics has all 6 keys, summary has all 5 keys")


# ═════════════════════════════════════════════════════════════
#  3. COMPLAINT SUBMISSION TESTS
# ═════════════════════════════════════════════════════════════
class TestComplaintSubmission(unittest.TestCase):
    """TC-SUB-xx: Test complaint submission and storage"""

    def setUp(self):
        self.client = get_client()
        init_db()  # ensure table exists

    # ── TC-SUB-01 ──
    def test_submit_valid_complaint(self):
        """TC-SUB-01: Valid form submission → 200 with complaint_id"""
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "Ramesh Kumar",
            "email":          "ramesh@example.com",
            "location":       "New Delhi",
            "complaint_text": "The train coach AC is not working since 2 days. Passengers are very uncomfortable.",
        })
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("complaint_id",          data)
        self.assertIn("department",            data)
        self.assertIn("priority",              data)
        self.assertIn("department_confidence", data)
        self.assertIn("priority_confidence",   data)
        self.assertEqual(data["status"], "Pending")
        self.assertTrue(data["complaint_id"].startswith("CMP"))
        print(f"  TC-SUB-01 PASS → ID={data['complaint_id']} dept={data['department']} prio={data['priority']}")

    # ── TC-SUB-02 ──
    def test_submit_missing_name(self):
        """TC-SUB-02: Missing citizen_name → 400 error"""
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "",
            "complaint_text": "Some complaint about something.",
        })
        self.assertEqual(res.status_code, 400)
        data = json.loads(res.data)
        self.assertIn("error", data)
        print(f"  TC-SUB-02 PASS → 400: {data['error']}")

    # ── TC-SUB-03 ──
    def test_submit_missing_complaint_text(self):
        """TC-SUB-03: Missing complaint_text → 400 error"""
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "John Doe",
            "complaint_text": "",
        })
        self.assertEqual(res.status_code, 400)
        print("  TC-SUB-03 PASS → 400 on empty complaint text")

    # ── TC-SUB-04 ──
    def test_submit_generates_unique_ids(self):
        """TC-SUB-04: Two submissions generate different Complaint IDs"""
        def submit():
            res = self.client.post("/submit_complaint", data={
                "citizen_name":   "Test User",
                "complaint_text": "Duplicate ID test complaint about banking fraud.",
            })
            return json.loads(res.data)["complaint_id"]

        id1 = submit()
        id2 = submit()
        self.assertNotEqual(id1, id2, "Complaint IDs must be unique")
        print(f"  TC-SUB-04 PASS → ID1={id1}, ID2={id2} (unique)")

    # ── TC-SUB-05 ──
    def test_complaint_id_format(self):
        """TC-SUB-05: Complaint ID follows CMP<YEAR>-XXXX format"""
        import re
        cid = generate_complaint_id()
        pattern = r"^CMP\d{4}-\d{4}$"
        self.assertRegex(cid, pattern, f"Invalid ID format: {cid}")
        print(f"  TC-SUB-05 PASS → ID format valid: {cid}")

    # ── TC-SUB-06 ──
    def test_submit_stores_in_database(self):
        """TC-SUB-06: Submitted complaint is retrievable from the database"""
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "DB Test User",
            "email":          "dbtest@example.com",
            "location":       "Mumbai",
            "complaint_text": "Internet service disruption for 5 days. SIM card not working.",
        })
        data = json.loads(res.data)
        cid  = data["complaint_id"]

        # Verify via track API
        track_res = self.client.get(f"/track_complaint?complaint_id={cid}")
        self.assertEqual(track_res.status_code, 200)
        row = json.loads(track_res.data)
        self.assertEqual(row["complaint_id"],  cid)
        self.assertEqual(row["citizen_name"], "DB Test User")
        self.assertEqual(row["status"],       "Pending")
        print(f"  TC-SUB-06 PASS → Complaint {cid} found in DB for DB Test User")


# ═════════════════════════════════════════════════════════════
#  4. COMPLAINT TRACKING TESTS
# ═════════════════════════════════════════════════════════════
class TestComplaintTracking(unittest.TestCase):
    """TC-TRACK-xx: Test tracking and status endpoints"""

    def setUp(self):
        self.client = get_client()
        init_db()

    def _submit(self, name="Tracker User", text="Railway platform is dirty and unhygienic."):
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   name,
            "complaint_text": text,
        })
        return json.loads(res.data)["complaint_id"]

    # ── TC-TRACK-01 ──
    def test_track_existing_complaint(self):
        """TC-TRACK-01: Valid Complaint ID returns complaint details"""
        cid = self._submit()
        res = self.client.get(f"/track_complaint?complaint_id={cid}")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data["complaint_id"], cid)
        self.assertIn("department",     data)
        self.assertIn("priority",       data)
        self.assertIn("status",         data)
        self.assertIn("citizen_name",   data)
        print(f"  TC-TRACK-01 PASS → Tracked {cid}: dept={data['department_label']}")

    # ── TC-TRACK-02 ──
    def test_track_nonexistent_complaint(self):
        """TC-TRACK-02: Invalid Complaint ID returns 404"""
        res = self.client.get("/track_complaint?complaint_id=CMP0000-9999")
        self.assertEqual(res.status_code, 404)
        data = json.loads(res.data)
        self.assertIn("error", data)
        print(f"  TC-TRACK-02 PASS → 404: {data['error']}")

    # ── TC-TRACK-03 ──
    def test_track_missing_id_param(self):
        """TC-TRACK-03: Missing complaint_id param returns 400"""
        res = self.client.get("/track_complaint")
        self.assertEqual(res.status_code, 400)
        print("  TC-TRACK-03 PASS → 400 on missing complaint_id")


# ═════════════════════════════════════════════════════════════
#  5. STATUS UPDATE TESTS
# ═════════════════════════════════════════════════════════════
class TestStatusUpdate(unittest.TestCase):
    """TC-STATUS-xx: Test complaint status update API"""

    def setUp(self):
        self.client = get_client()
        init_db()

    def _submit(self):
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "Status Tester",
            "complaint_text": "Water pipeline is broken in our locality causing flooding.",
        })
        return json.loads(res.data)["complaint_id"]

    # ── TC-STATUS-01 ──
    def test_mark_solved(self):
        """TC-STATUS-01: Update status to 'Solved'"""
        cid = self._submit()
        res = self.client.post(
            "/update_status",
            data=json.dumps({"complaint_id": cid, "status": "Solved"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data["success"])
        self.assertEqual(data["status"], "Solved")
        print(f"  TC-STATUS-01 PASS → {cid} marked Solved")

    # ── TC-STATUS-02 ──
    def test_mark_in_progress(self):
        """TC-STATUS-02: Update status to 'In Progress'"""
        cid = self._submit()
        res = self.client.post(
            "/update_status",
            data=json.dumps({"complaint_id": cid, "status": "In Progress"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data["status"], "In Progress")
        print(f"  TC-STATUS-02 PASS → {cid} marked In Progress")

    # ── TC-STATUS-03 ──
    def test_mark_pending(self):
        """TC-STATUS-03: Update status to 'Pending'"""
        cid = self._submit()
        res = self.client.post(
            "/update_status",
            data=json.dumps({"complaint_id": cid, "status": "Pending"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data["status"], "Pending")
        print(f"  TC-STATUS-03 PASS → {cid} marked Pending")

    # ── TC-STATUS-04 ──
    def test_invalid_status_value(self):
        """TC-STATUS-04: Invalid status value → 400 error"""
        cid = self._submit()
        res = self.client.post(
            "/update_status",
            data=json.dumps({"complaint_id": cid, "status": "Deleted"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        data = json.loads(res.data)
        self.assertIn("error", data)
        print(f"  TC-STATUS-04 PASS → 400 on invalid status 'Deleted'")

    # ── TC-STATUS-05 ──
    def test_status_persists_in_db(self):
        """TC-STATUS-05: Status change is stored and retrievable"""
        cid = self._submit()
        self.client.post(
            "/update_status",
            data=json.dumps({"complaint_id": cid, "status": "Solved"}),
            content_type="application/json",
        )
        # Verify via track API
        res = self.client.get(f"/track_complaint?complaint_id={cid}")
        data = json.loads(res.data)
        self.assertEqual(data["status"], "Solved")
        print(f"  TC-STATUS-05 PASS → {cid} persisted as Solved in DB")

    # ── TC-STATUS-06 ──
    def test_status_cycle(self):
        """TC-STATUS-06: Status can cycle Pending → In Progress → Solved → Pending"""
        cid = self._submit()
        for status in ["In Progress", "Solved", "Pending"]:
            res = self.client.post(
                "/update_status",
                data=json.dumps({"complaint_id": cid, "status": status}),
                content_type="application/json",
            )
            self.assertEqual(res.status_code, 200)
        print(f"  TC-STATUS-06 PASS → full status cycle works")


# ═════════════════════════════════════════════════════════════
#  6. AUTHENTICATION TESTS
# ═════════════════════════════════════════════════════════════
class TestAuthentication(unittest.TestCase):
    """TC-AUTH-xx: Test department login/logout"""

    def setUp(self):
        self.client = get_client()

    # ── TC-AUTH-01 ──
    def test_login_valid_railways(self):
        """TC-AUTH-01: Valid login for 'railways' → redirect to dashboard"""
        res = self.client.post("/login", data={
            "username": "railways", "password": "1234"
        }, follow_redirects=False)
        self.assertIn(res.status_code, [301, 302])
        self.assertIn("dashboard", res.headers.get("Location", ""))
        print("  TC-AUTH-01 PASS → railways login redirects to /dashboard")

    # ── TC-AUTH-02 ──
    def test_login_valid_all_departments(self):
        """TC-AUTH-02: All 8 department logins work with password 1234"""
        departments = ["railways", "health", "rbi", "police",
                       "traffic", "trai", "incometax", "housing"]
        for dept in departments:
            res = self.client.post("/login", data={
                "username": dept, "password": "1234"
            }, follow_redirects=False)
            self.assertIn(res.status_code, [301, 302],
                          f"Login failed for: {dept}")
        print(f"  TC-AUTH-02 PASS → all {len(departments)} department logins work")

    # ── TC-AUTH-03 ──
    def test_login_wrong_password(self):
        """TC-AUTH-03: Wrong password → stay on login page (200)"""
        res = self.client.post("/login", data={
            "username": "railways", "password": "wrong"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid credentials", res.data)
        print("  TC-AUTH-03 PASS → wrong password shows error message")

    # ── TC-AUTH-04 ──
    def test_login_invalid_username(self):
        """TC-AUTH-04: Unknown username → stay on login page"""
        res = self.client.post("/login", data={
            "username": "admin", "password": "1234"
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid credentials", res.data)
        print("  TC-AUTH-04 PASS → unknown username blocked")

    # ── TC-AUTH-05 ──
    def test_dashboard_requires_login(self):
        """TC-AUTH-05: /dashboard without login → redirect to /login"""
        res = self.client.get("/dashboard", follow_redirects=False)
        self.assertIn(res.status_code, [301, 302])
        self.assertIn("login", res.headers.get("Location", ""))
        print("  TC-AUTH-05 PASS → /dashboard requires authentication")

    # ── TC-AUTH-06 ──
    def test_logout_clears_session(self):
        """TC-AUTH-06: Logout → session cleared → dashboard redirects to login"""
        with self.client.session_transaction() as sess:
            sess["user"]        = "railways"
            sess["department"]  = "RailMinIndia"
            sess["dept_display"] = "Indian Railways"

        self.client.get("/logout", follow_redirects=False)

        res = self.client.get("/dashboard", follow_redirects=False)
        self.assertIn(res.status_code, [301, 302])
        print("  TC-AUTH-06 PASS → logout clears session")

    # ── TC-AUTH-07 ──
    def test_username_case_insensitive(self):
        """TC-AUTH-07: Login username is case-insensitive (RAILWAYS = railways)"""
        res = self.client.post("/login", data={
            "username": "RAILWAYS", "password": "1234"
        }, follow_redirects=False)
        self.assertIn(res.status_code, [301, 302],
                      "Uppercase username should work")
        print("  TC-AUTH-07 PASS → username RAILWAYS works same as railways")


# ═════════════════════════════════════════════════════════════
#  7. PAGE RENDER TESTS
# ═════════════════════════════════════════════════════════════
class TestPageRendering(unittest.TestCase):
    """TC-PAGE-xx: Test all pages return 200 and key content"""

    def setUp(self):
        self.client = get_client()

    def _login(self):
        with self.client.session_transaction() as sess:
            sess["user"]         = "railways"
            sess["department"]   = "RailMinIndia"
            sess["dept_display"] = "Indian Railways"

    # ── TC-PAGE-01 ──
    def test_index_page(self):
        """TC-PAGE-01: GET / → 200 with hero content"""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"GrievAI", res.data)
        self.assertIn(b"AI-Based", res.data)
        print("  TC-PAGE-01 PASS → / renders with GrievAI branding")

    # ── TC-PAGE-02 ──
    def test_complaint_page(self):
        """TC-PAGE-02: GET /complaint → 200 with form"""
        res = self.client.get("/complaint")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"complaint_text", res.data)
        self.assertIn(b"citizen_name",   res.data)
        print("  TC-PAGE-02 PASS → /complaint renders form fields")

    # ── TC-PAGE-03 ──
    def test_login_page(self):
        """TC-PAGE-03: GET /login → 200 with login form"""
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"username", res.data)
        self.assertIn(b"password", res.data)
        print("  TC-PAGE-03 PASS → /login renders auth form")

    # ── TC-PAGE-04 ──
    def test_analytics_page(self):
        """TC-PAGE-04: GET /analytics → 200 with Chart.js"""
        res = self.client.get("/analytics")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"chart.js", res.data.lower())
        print("  TC-PAGE-04 PASS → /analytics includes Chart.js")

    # ── TC-PAGE-05 ──
    def test_complaint_status_page(self):
        """TC-PAGE-05: GET /complaint_status → 200 with tracking form"""
        res = self.client.get("/complaint_status")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"complaintIdInput", res.data)
        print("  TC-PAGE-05 PASS → /complaint_status renders tracker")

    # ── TC-PAGE-06 ──
    def test_dashboard_with_session(self):
        """TC-PAGE-06: GET /dashboard with valid session → 200"""
        self._login()
        res = self.client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Indian Railways", res.data)
        print("  TC-PAGE-06 PASS → /dashboard renders for Indian Railways")


# ═════════════════════════════════════════════════════════════
#  8. DATABASE TESTS
# ═════════════════════════════════════════════════════════════
class TestDatabase(unittest.TestCase):
    """TC-DB-xx: Test SQLite database operations"""

    def setUp(self):
        init_db()
        self.client = get_client()

    # ── TC-DB-01 ──
    def test_db_connection(self):
        """TC-DB-01: Database connection and table exist"""
        db = get_db()
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='complaints'"
        ).fetchone()
        db.close()
        self.assertIsNotNone(tables, "complaints table must exist")
        print("  TC-DB-01 PASS → complaints table exists in SQLite")

    # ── TC-DB-02 ──
    def test_db_schema(self):
        """TC-DB-02: complaints table has all required columns"""
        db = get_db()
        cols = [row[1] for row in db.execute("PRAGMA table_info(complaints)").fetchall()]
        db.close()
        required = [
            "complaint_id", "citizen_name", "email", "location",
            "complaint_text", "department", "department_label",
            "department_confidence", "priority", "priority_confidence",
            "status", "image_path", "timestamp",
        ]
        for col in required:
            self.assertIn(col, cols, f"Missing column: {col}")
        print(f"  TC-DB-02 PASS → all {len(required)} required columns present")

    # ── TC-DB-03 ──
    def test_get_complaints_api(self):
        """TC-DB-03: GET /complaints returns a JSON list"""
        res = self.client.get("/complaints")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIsInstance(data, list)
        print(f"  TC-DB-03 PASS → /complaints returns list with {len(data)} items")

    # ── TC-DB-04 ──
    def test_get_complaints_department_filter(self):
        """TC-DB-04: GET /complaints?department=RailMinIndia filters correctly"""
        # Submit a railway complaint
        self.client.post("/submit_complaint", data={
            "citizen_name":   "Filter Tester",
            "complaint_text": "Train is always late. Railway punctuality is very poor.",
        })
        res = self.client.get("/complaints?department=RailMinIndia")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIsInstance(data, list)
        for item in data:
            self.assertEqual(item["department"], "RailMinIndia")
        print(f"  TC-DB-04 PASS → department filter returns {len(data)} railway complaints")

    # ── TC-DB-05 ──
    def test_default_status_is_pending(self):
        """TC-DB-05: Newly submitted complaint has default status 'Pending'"""
        res = self.client.post("/submit_complaint", data={
            "citizen_name":   "Default Status Test",
            "complaint_text": "Water supply disrupted in our area for 3 days.",
        })
        data = json.loads(res.data)
        self.assertEqual(data["status"], "Pending")
        print(f"  TC-DB-05 PASS → new complaint {data['complaint_id']} is Pending")


# ─────────────────────────────────────────────────────────────
#  RUNNER
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 65)
    print("  GrievAI - Complete Test Suite")
    print("  AI-Powered Public Complaint Categorization System")
    print("=" * 65 + "\n")

    loader = unittest.TestLoader()
    suite  = unittest.TestSuite()

    test_classes = [
        ("1. AI Department Prediction",  TestDepartmentPrediction),
        ("2. AI Priority Prediction",    TestPriorityPrediction),
        ("3. Prediction APIs",           TestPredictAPIs),
        ("4. Complaint Submission",      TestComplaintSubmission),
        ("5. Complaint Tracking",        TestComplaintTracking),
        ("6. Status Updates",            TestStatusUpdate),
        ("7. Authentication",            TestAuthentication),
        ("8. Page Rendering",            TestPageRendering),
        ("9. Database Operations",       TestDatabase),
    ]

    for section_name, cls in test_classes:
        print("\n" + "-" * 65)
        print("  " + section_name)
        print("-" * 65)
        s = loader.loadTestsFromTestCase(cls)
        suite.addTests(s)

    runner = unittest.TextTestRunner(
        verbosity=0,
        stream=sys.stdout,
        descriptions=True,
    )
    result = runner.run(suite)

    print("\n" + "=" * 65)
    total   = result.testsRun
    passed  = total - len(result.failures) - len(result.errors)
    failed  = len(result.failures) + len(result.errors)
    print("  RESULTS:  {}/{} passed  |  {} failed".format(passed, total, failed))
    if failed == 0:
        print("  [OK] ALL TESTS PASSED")
    else:
        print("  [FAIL] SOME TESTS FAILED - check output above")
    print("=" * 65 + "\n")

    sys.exit(0 if result.wasSuccessful() else 1)
