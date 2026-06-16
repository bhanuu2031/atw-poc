"""
SQLite caching layer for dealer health scores.
Caches computed scores for 1 hour to avoid redundant re-computation
and to stay within Dataverse API rate limits in production.
"""

import sqlite3
import json
import time
import os
from pathlib import Path

# Database lives in backend/db/
_DB_PATH = Path(__file__).parent / "scores.db"
_TTL_SECONDS = 3600  # 1 hour


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the scores table if it doesn't exist."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS score_cache (
                dealer_id   TEXT PRIMARY KEY,
                score_json  TEXT NOT NULL,
                cached_at   REAL NOT NULL
            )
        """)
        conn.commit()


def get_cached_score(dealer_id: str) -> dict | None:
    """
    Return a cached score if it exists and is within TTL.
    Returns None if not found or expired.
    """
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT score_json, cached_at FROM score_cache WHERE dealer_id = ?",
            (dealer_id,)
        ).fetchone()

    if row is None:
        return None

    age = time.time() - row["cached_at"]
    if age > _TTL_SECONDS:
        return None  # Expired

    return json.loads(row["score_json"])


def set_cached_score(dealer_id: str, score_data: dict) -> None:
    """Insert or replace a score in the cache."""
    with _get_conn() as conn:
        conn.execute("""
            INSERT INTO score_cache (dealer_id, score_json, cached_at)
            VALUES (?, ?, ?)
            ON CONFLICT(dealer_id) DO UPDATE SET
                score_json = excluded.score_json,
                cached_at  = excluded.cached_at
        """, (dealer_id, json.dumps(score_data), time.time()))
        conn.commit()


def get_all_cached_scores() -> list[dict]:
    """Return all non-expired cached scores, sorted by composite_score desc."""
    cutoff = time.time() - _TTL_SECONDS
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT score_json FROM score_cache WHERE cached_at > ? ORDER BY cached_at DESC",
            (cutoff,)
        ).fetchall()
    return [json.loads(r["score_json"]) for r in rows]


def invalidate_cache(dealer_id: str | None = None) -> None:
    """
    Invalidate cache for a specific dealer, or all dealers if dealer_id is None.
    """
    with _get_conn() as conn:
        if dealer_id:
            conn.execute("DELETE FROM score_cache WHERE dealer_id = ?", (dealer_id,))
        else:
            conn.execute("DELETE FROM score_cache")
        conn.commit()


def cache_stats() -> dict:
    """Return cache statistics for the health endpoint."""
    cutoff = time.time() - _TTL_SECONDS
    with _get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM score_cache").fetchone()[0]
        fresh = conn.execute(
            "SELECT COUNT(*) FROM score_cache WHERE cached_at > ?", (cutoff,)
        ).fetchone()[0]
    return {"total_entries": total, "fresh_entries": fresh, "ttl_seconds": _TTL_SECONDS}
