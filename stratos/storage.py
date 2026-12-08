import sqlite3, json
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path("data/stratos.db")

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            report_json TEXT NOT NULL
        )""")

def save_report(report: dict):
    init_db()
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO reports(company_name, created_at, report_json) VALUES (?, ?, ?)",
            (report["company_name"], report["created_at"], json.dumps(report, ensure_ascii=False))
        )

def list_reports(limit=20):
    init_db()
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute(
            "SELECT id, company_name, created_at FROM reports ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return rows
