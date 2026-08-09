import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "complaints.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            citizen_name TEXT NOT NULL,
            email TEXT,
            location TEXT,
            complaint_text TEXT NOT NULL,
            department TEXT NOT NULL,
            department_label TEXT NOT NULL,
            department_confidence REAL,
            priority TEXT NOT NULL,
            priority_confidence REAL,
            status TEXT DEFAULT 'Pending',
            image_path TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
