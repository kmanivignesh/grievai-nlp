"""
export_resolved_complaints.py
------------------------------
Exports resolved (status='Solved') complaints from complaints.db
into per-department text files for use as knowledge base context.

Run from the Application/ directory:
    python knowledge_base/export_resolved_complaints.py
"""

import os
import sys

# Allow import of database module from Application/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.init_db import get_db

KB_DIR = os.path.dirname(os.path.abspath(__file__))


def export_resolved_complaints():
    db = get_db()

    # Fetch all solved complaints
    rows = db.execute("""
        SELECT department, department_label, complaint_text, priority, timestamp
        FROM complaints
        WHERE status = 'Solved'
        ORDER BY department, timestamp DESC
    """).fetchall()
    db.close()

    if not rows:
        print("[INFO] No solved complaints found yet. Skipping export.")
        print("       This file will auto-populate as officials resolve complaints.")
        return

    # Group by department
    by_dept = {}
    for row in rows:
        dept = row["department"]
        if dept not in by_dept:
            by_dept[dept] = []
        by_dept[dept].append(dict(row))

    # Write one file per department
    for dept, complaints in by_dept.items():
        dept_dir = os.path.join(KB_DIR, dept)
        os.makedirs(dept_dir, exist_ok=True)
        out_path = os.path.join(dept_dir, "resolved_cases.txt")

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"RESOLVED COMPLAINT CASES — {dept}\n")
            f.write("=" * 60 + "\n\n")
            f.write("These are real complaints that were successfully resolved.\n")
            f.write("Use these as reference when drafting responses.\n\n")

            for i, c in enumerate(complaints, 1):
                f.write(f"CASE {i}\n")
                f.write(f"Priority : {c['priority']}\n")
                f.write(f"Date     : {c['timestamp']}\n")
                f.write(f"Complaint: {c['complaint_text']}\n")
                f.write(f"Status   : Solved\n")
                f.write("-" * 40 + "\n\n")

        print(f"[OK] Exported {len(complaints)} resolved cases for {dept} → {out_path}")

    total = sum(len(v) for v in by_dept.values())
    print(f"\n[DONE] Exported {total} total resolved complaints across {len(by_dept)} departments.")


if __name__ == "__main__":
    export_resolved_complaints()
