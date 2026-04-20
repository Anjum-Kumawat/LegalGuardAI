# data/benchmark_data.py — Curated test sites for benchmark evaluation
#
# Each site has an "expected" grade range based on privacy expert consensus
# (from sources like ToS;DR, Privacy Badger, and academic literature).
# LegalGuard's output is compared against these to measure accuracy.

BENCHMARK_SITES = [
    {
        "url":          "https://duckduckgo.com",
        "display":      "DuckDuckGo",
        "expected":     "A",
        "expected_range": ["A+", "A", "B+"],
        "reputation":   "privacy-first",
        "notes":        "Privacy-focused search engine with minimal tracking (ToS;DR Class A).",
    },
    {
        "url":          "https://signal.org",
        "display":      "Signal",
        "expected":     "A",
        "expected_range": ["A+", "A", "B+"],
        "reputation":   "privacy-first",
        "notes":        "End-to-end encrypted messenger, open source, minimal data collection.",
    },
    {
        "url":          "https://protonmail.com",
        "display":      "ProtonMail",
        "expected":     "A",
        "expected_range": ["A+", "A", "B+"],
        "reputation":   "privacy-first",
        "notes":        "Encrypted email provider based in Switzerland.",
    },
    {
        "url":          "https://www.wikipedia.org",
        "display":      "Wikipedia",
        "expected":     "A",
        "expected_range": ["A", "B+", "B"],
        "reputation":   "non-profit",
        "notes":        "Non-profit, minimal data collection, transparent policies.",
    },
    {
        "url":          "https://www.apple.com",
        "display":      "Apple",
        "expected":     "B",
        "expected_range": ["A", "B+", "B"],
        "reputation":   "major-brand",
        "notes":        "Generally privacy-conscious but has data collection for services.",
    },
    {
        "url":          "https://www.netflix.com",
        "display":      "Netflix",
        "expected":     "C",
        "expected_range": ["B", "C+", "C"],
        "reputation":   "streaming",
        "notes":        "Streaming service with significant data collection for recommendations.",
    },
    {
        "url":          "https://www.spotify.com",
        "display":      "Spotify",
        "expected":     "C",
        "expected_range": ["B", "C+", "C"],
        "reputation":   "streaming",
        "notes":        "Music streaming with tracking, third-party sharing, arbitration.",
    },
    {
        "url":          "https://www.linkedin.com",
        "display":      "LinkedIn",
        "expected":     "C",
        "expected_range": ["C+", "C", "D"],
        "reputation":   "social",
        "notes":        "Professional network with extensive data sharing to advertisers.",
    },
    {
        "url":          "https://www.facebook.com",
        "display":      "Facebook",
        "expected":     "D",
        "expected_range": ["C", "D", "F"],
        "reputation":   "bad-actor",
        "notes":        "Extensive tracking, perpetual content license, controversial history (ToS;DR Class E).",
    },
    {
        "url":          "https://www.tiktok.com",
        "display":      "TikTok",
        "expected":     "D",
        "expected_range": ["D", "F"],
        "reputation":   "bad-actor",
        "notes":        "Heavy data collection, international transfers, broad advertising sharing.",
    },
]


def get_benchmark_sites():
    return BENCHMARK_SITES


def get_expected_info(url: str):
    """Returns the expected grade dict for a given URL, or None."""
    for site in BENCHMARK_SITES:
        if site["url"] == url:
            return site
    return None


# ═══════════════════════════════════════════════════════════
# BENCHMARK RESULT CACHE — uses SQLite
# ═══════════════════════════════════════════════════════════
import sqlite3
import json
from pathlib import Path

_DB_PATH = Path(__file__).resolve().parent.parent / "audit_history.db"


def _init_benchmark_table():
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS benchmark_cache (
            url          TEXT PRIMARY KEY,
            region       TEXT NOT NULL,
            grade        TEXT,
            score        REAL,
            emoji        TEXT,
            color        TEXT,
            summary_json TEXT,
            total        INTEGER,
            timestamp    TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_benchmark_result(url, region, score_info, summary, total):
    """Cache a benchmark result."""
    _init_benchmark_table()
    from datetime import datetime
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT OR REPLACE INTO benchmark_cache
        (url, region, grade, score, emoji, color, summary_json, total, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        url, region,
        score_info["grade"], score_info["score"],
        score_info.get("emoji", ""), score_info.get("color", ""),
        json.dumps(summary), total,
        datetime.now().isoformat(timespec="seconds"),
    ))
    conn.commit()
    conn.close()


def get_benchmark_result(url, region):
    """Get cached result for a URL+region, or None."""
    _init_benchmark_table()
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM benchmark_cache WHERE url = ? AND region = ?",
        (url, region),
    )
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["summary"] = json.loads(d.pop("summary_json"))
        return d
    return None


def clear_benchmark_cache():
    _init_benchmark_table()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM benchmark_cache")
    conn.commit()
    conn.close()
