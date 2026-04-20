# data/history.py — SQLite-backed audit history

import sqlite3
from datetime import datetime
from pathlib import Path

_DB_PATH = Path(__file__).resolve().parent.parent / "audit_history.db"


def _init_db():
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audits (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            url           TEXT NOT NULL,
            policy_url    TEXT,
            region        TEXT NOT NULL,
            score         REAL NOT NULL,
            grade         TEXT NOT NULL,
            total_clauses INTEGER,
            violations    INTEGER,
            cautions      INTEGER,
            compliants    INTEGER,
            detected_lang TEXT,
            timestamp     TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_audit(url, policy_url, region, score_info, summary, total_clauses, detected_lang):
    _init_db()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO audits (url, policy_url, region, score, grade, total_clauses,
                            violations, cautions, compliants, detected_lang, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        url, policy_url, region,
        score_info["score"], score_info["grade"],
        total_clauses,
        summary.get("violation", 0),
        summary.get("caution",   0),
        summary.get("compliant", 0),
        detected_lang,
        datetime.now().isoformat(timespec="seconds"),
    ))
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_recent_audits(limit=10):
    _init_db()
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM audits ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_all_audits():
    _init_db()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM audits")
    conn.commit()
    conn.close()


def get_audit_by_id(audit_id):
    _init_db()
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM audits WHERE id = ?", (audit_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None
