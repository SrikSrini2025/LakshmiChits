"""
SQLite database setup and table definitions for Lakshmi Chits.
"""
import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lakshmi_chits.db")


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Initialize all database tables and seed default data."""
    conn = get_db()
    cursor = conn.cursor()

    # Watchlists table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Watchlist stocks junction table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS watchlist_stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            watchlist_id INTEGER NOT NULL,
            ticker TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (watchlist_id) REFERENCES watchlists(id) ON DELETE CASCADE,
            UNIQUE(watchlist_id, ticker)
        )
    """)

    # Stock data cache
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_cache (
            ticker TEXT NOT NULL,
            data_type TEXT NOT NULL,
            data TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (ticker, data_type)
        )
    """)

    # App settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Alert log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alert_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            alert_type TEXT NOT NULL,
            details TEXT
        )
    """)

    # Zone change tracking for watchlist movers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS zone_history (
            ticker TEXT NOT NULL,
            zone TEXT NOT NULL,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (ticker, recorded_at)
        )
    """)

    # Seed default watchlists
    default_watchlists = ["My Personal", "For IRA", "For Roth"]
    for name in default_watchlists:
        cursor.execute(
            "INSERT OR IGNORE INTO watchlists (name) VALUES (?)", (name,)
        )

    # Seed default settings
    default_settings = {
        "alert_enabled": "true",
        "alert_morning_time": "09:00",
        "alert_afternoon_time": "15:00",
        "default_sector": "Technology",
        "default_chart_timeframe": "1D",
    }
    for key, value in default_settings.items():
        cursor.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )

    conn.commit()
    conn.close()


# --- Watchlist operations ---

def get_watchlists():
    conn = get_db()
    rows = conn.execute("SELECT * FROM watchlists ORDER BY id").fetchall()
    result = []
    for row in rows:
        stock_count = conn.execute(
            "SELECT COUNT(*) as cnt FROM watchlist_stocks WHERE watchlist_id = ?",
            (row["id"],)
        ).fetchone()["cnt"]
        result.append({
            "id": row["id"],
            "name": row["name"],
            "created_at": row["created_at"],
            "stock_count": stock_count,
        })
    conn.close()
    return result


def create_watchlist(name: str):
    conn = get_db()
    try:
        conn.execute("INSERT INTO watchlists (name) VALUES (?)", (name,))
        conn.commit()
        wl = conn.execute(
            "SELECT * FROM watchlists WHERE name = ?", (name,)
        ).fetchone()
        conn.close()
        return {"id": wl["id"], "name": wl["name"], "created_at": wl["created_at"]}
    except sqlite3.IntegrityError:
        conn.close()
        return None


def delete_watchlist(watchlist_id: int):
    conn = get_db()
    conn.execute("DELETE FROM watchlists WHERE id = ?", (watchlist_id,))
    conn.commit()
    conn.close()


def get_watchlist_stocks(watchlist_id: int):
    conn = get_db()
    rows = conn.execute(
        """SELECT ws.ticker, ws.added_at FROM watchlist_stocks ws
           WHERE ws.watchlist_id = ? ORDER BY ws.added_at DESC""",
        (watchlist_id,),
    ).fetchall()
    conn.close()
    return [{"ticker": r["ticker"], "added_at": r["added_at"]} for r in rows]


def add_stock_to_watchlist(watchlist_id: int, ticker: str):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO watchlist_stocks (watchlist_id, ticker) VALUES (?, ?)",
            (watchlist_id, ticker.upper()),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def remove_stock_from_watchlist(watchlist_id: int, ticker: str):
    conn = get_db()
    conn.execute(
        "DELETE FROM watchlist_stocks WHERE watchlist_id = ? AND ticker = ?",
        (watchlist_id, ticker.upper()),
    )
    conn.commit()
    conn.close()


# --- Settings operations ---

def get_settings():
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}


def update_setting(key: str, value: str):
    conn = get_db()
    conn.execute(
        """INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
           ON CONFLICT(key) DO UPDATE SET value = ?, updated_at = ?""",
        (key, value, datetime.now().isoformat(), value, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


# --- Cache operations ---

def get_cached_data(ticker: str, data_type: str):
    conn = get_db()
    row = conn.execute(
        "SELECT data, updated_at FROM stock_cache WHERE ticker = ? AND data_type = ?",
        (ticker.upper(), data_type),
    ).fetchone()
    conn.close()
    if row:
        return {"data": json.loads(row["data"]), "updated_at": row["updated_at"]}
    return None


def set_cached_data(ticker: str, data_type: str, data: dict):
    conn = get_db()
    conn.execute(
        """INSERT INTO stock_cache (ticker, data_type, data, updated_at) VALUES (?, ?, ?, ?)
           ON CONFLICT(ticker, data_type) DO UPDATE SET data = ?, updated_at = ?""",
        (
            ticker.upper(),
            data_type,
            json.dumps(data, default=str),
            datetime.now().isoformat(),
            json.dumps(data, default=str),
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def clear_cache():
    conn = get_db()
    conn.execute("DELETE FROM stock_cache")
    conn.commit()
    conn.close()


# --- Zone history ---

def record_zone(ticker: str, zone: str):
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO zone_history (ticker, zone, recorded_at) VALUES (?, ?, ?)",
        (ticker.upper(), zone, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_last_zone(ticker: str):
    conn = get_db()
    row = conn.execute(
        "SELECT zone FROM zone_history WHERE ticker = ? ORDER BY recorded_at DESC LIMIT 1",
        (ticker.upper(),),
    ).fetchone()
    conn.close()
    return row["zone"] if row else None


# --- Alert log ---

def log_alert(alert_type: str, details: str):
    conn = get_db()
    conn.execute(
        "INSERT INTO alert_log (alert_type, details) VALUES (?, ?)",
        (alert_type, details),
    )
    conn.commit()
    conn.close()
