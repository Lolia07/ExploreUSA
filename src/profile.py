import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "exploreusa_memory.db"


def init_profile():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS user_profile (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)


def get_profile():
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute("SELECT key, value FROM user_profile").fetchall()
    profile = {}
    for key, value in rows:
        try:
            profile[key] = json.loads(value)
        except json.JSONDecodeError:
            profile[key] = value
    return profile


def update_profile(key: str, value):
    encoded = json.dumps(value, ensure_ascii=False)
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO user_profile (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, encoded)
        )


def clear_profile():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM user_profile")
