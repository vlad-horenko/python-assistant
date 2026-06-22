import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Optional

from app.config import CHAT_DB_PATH


def init_chat_db() -> None:
    with sqlite3.connect(CHAT_DB_PATH) as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_user_id INTEGER PRIMARY KEY,
            telegram_username TEXT,
            first_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (telegram_user_id) REFERENCES users(telegram_user_id)
        )
        """)

        conn.commit()


@contextmanager
def get_conn():
    conn = sqlite3.connect(CHAT_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def upsert_user(
    telegram_user_id: int,
    telegram_username: Optional[str] = None,
    first_name: Optional[str] = None,
) -> None:
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO users (telegram_user_id, telegram_username, first_name)
        VALUES (?, ?, ?)
        ON CONFLICT(telegram_user_id) DO UPDATE SET
            telegram_username=excluded.telegram_username,
            first_name=excluded.first_name
        """, (telegram_user_id, telegram_username, first_name))
        conn.commit()


def add_message(telegram_user_id: int, role: str, content: str) -> None:
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO messages (telegram_user_id, role, content)
        VALUES (?, ?, ?)
        """, (telegram_user_id, role, content))
        conn.commit()


def get_last_messages(telegram_user_id: int, limit: int = 5) -> List[Dict[str, str]]:
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT role, content
        FROM messages
        WHERE telegram_user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """, (telegram_user_id, limit))
        rows = cursor.fetchall()

    rows = list(reversed(rows))
    return [{"role": row["role"], "content": row["content"]} for row in rows]

def clear_user_history(telegram_user_id: int) -> None:
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM messages WHERE telegram_user_id = ?",
            (telegram_user_id,),
        )
        conn.commit()