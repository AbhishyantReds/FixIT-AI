"""
FixIT AI — database.py
SQLite connection management and table creation for the FixIT AI incident system.
"""

import sqlite3
import os
from datetime import datetime

# Database path relative to this file's location
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "db")
DB_PATH = os.path.join(DB_DIR, "incidents.db")


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set to sqlite3.Row."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # better concurrent read performance
    return conn


def create_tables() -> None:
    """Create incidents and feedback tables if they don't exist."""
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                application_name TEXT NOT NULL,
                failed_step TEXT NOT NULL,
                issue_description TEXT NOT NULL,
                environment TEXT NOT NULL,
                incident_date TEXT NOT NULL,
                resolution_notes TEXT DEFAULT '',
                resolution_status TEXT NOT NULL DEFAULT 'Unresolved',
                embedding_id TEXT,
                usage_count INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL,
                query TEXT NOT NULL,
                was_helpful INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
            )
        """)
        conn.commit()
        print("[FixIT AI] Database tables created/verified.")
    finally:
        conn.close()


def increment_usage_count(incident_id: str) -> None:
    """Increment the usage_count for a given incident (learning signal)."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE incidents SET usage_count = usage_count + 1 WHERE incident_id = ?",
            (incident_id,)
        )
        conn.commit()
    finally:
        conn.close()


def get_max_usage_count() -> int:
    """Return the maximum usage_count across all incidents (for normalization)."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT MAX(usage_count) as max_count FROM incidents").fetchone()
        return row["max_count"] if row and row["max_count"] else 1
    finally:
        conn.close()


def get_incidents_by_ids(incident_ids: list) -> list:
    """Fetch full incident details for a list of incident_ids."""
    if not incident_ids:
        return []
    conn = get_connection()
    try:
        placeholders = ",".join("?" for _ in incident_ids)
        rows = conn.execute(
            f"SELECT * FROM incidents WHERE incident_id IN ({placeholders})",
            incident_ids
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_all_incidents() -> list:
    """Return all incidents from SQLite."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM incidents ORDER BY incident_date DESC").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def insert_incident(data: dict) -> None:
    """Insert a single incident into SQLite."""
    conn = get_connection()
    try:
        conn.execute("""
            INSERT OR REPLACE INTO incidents 
            (incident_id, application_name, failed_step, issue_description,
             environment, incident_date, resolution_notes, resolution_status,
             embedding_id, usage_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["incident_id"],
            data["application_name"],
            data["failed_step"],
            data["issue_description"],
            data["environment"],
            data["incident_date"],
            data.get("resolution_notes", ""),
            data.get("resolution_status", "Unresolved"),
            data.get("embedding_id", ""),
            data.get("usage_count", 0)
        ))
        conn.commit()
    finally:
        conn.close()


def update_resolution(incident_id: str, resolution_notes: str, resolution_status: str = "Resolved") -> bool:
    """Update resolution notes and status for a given incident."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE incidents SET resolution_notes = ?, resolution_status = ? WHERE incident_id = ?",
            (resolution_notes, resolution_status, incident_id)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def store_feedback(incident_id: str, query: str, was_helpful: bool) -> None:
    """Store user feedback on a suggestion."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO feedback (incident_id, query, was_helpful, timestamp) VALUES (?, ?, ?, ?)",
            (incident_id, query, int(was_helpful), datetime.now().isoformat())
        )
        conn.commit()
        if was_helpful:
            increment_usage_count(incident_id)
    finally:
        conn.close()


def get_analytics() -> dict:
    """Return analytics data: top apps, top failed steps, resolution ratio."""
    conn = get_connection()
    try:
        # Top 5 applications by incident count
        top_apps = conn.execute("""
            SELECT application_name, COUNT(*) as count 
            FROM incidents 
            GROUP BY application_name 
            ORDER BY count DESC 
            LIMIT 5
        """).fetchall()

        # Top 3 failed steps
        top_steps = conn.execute("""
            SELECT failed_step, COUNT(*) as count 
            FROM incidents 
            GROUP BY failed_step 
            ORDER BY count DESC 
            LIMIT 3
        """).fetchall()

        # Resolved vs Unresolved
        resolution_stats = conn.execute("""
            SELECT resolution_status, COUNT(*) as count 
            FROM incidents 
            GROUP BY resolution_status
        """).fetchall()

        return {
            "top_apps": [{"application_name": r["application_name"], "count": r["count"]} for r in top_apps],
            "top_failed_steps": [{"failed_step": r["failed_step"], "count": r["count"]} for r in top_steps],
            "resolution_stats": [{"status": r["resolution_status"], "count": r["count"]} for r in resolution_stats],
        }
    finally:
        conn.close()


# Auto-create tables on import
create_tables()
