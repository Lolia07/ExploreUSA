
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "exploreusa_memory.db"


def init_memory():
    """Initialize the database and create the chat history table."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_message(role, content):
    """Save a chat message to the database."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO messages (role, content) VALUES (?, ?)",
            (role, content)
        )


def load_messages():
    """Load saved chat messages in chronological order."""
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages ORDER BY id"
        ).fetchall()

    return [
        {"role": role, "content": content}
        for role, content in rows
    ]


def clear_messages():
    """Delete all saved chat messages."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM messages")
