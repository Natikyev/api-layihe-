import sqlite3
from pathlib import Path
from typing import Iterator

DB_PATH = Path(__file__).parent / "expenses.db"


def get_connection() -> sqlite3.Connection:
    """Yeni SQLite bağlantısı açır. Nəticə sətirlərinə ad ilə müraciət etmək mümkündür."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite-da xarici açarlar default söndürülüdür
    return conn


def init_db() -> None:
    """Cədvəllər yoxdursa yaradır (tətbiq işə düşəndə bir dəfə çağırılır)."""
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tokens (
                token      TEXT PRIMARY KEY,
                user_id    INTEGER NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id        INTEGER NOT NULL,
                title          TEXT NOT NULL,
                amount         REAL NOT NULL CHECK (amount > 0),
                type           TEXT NOT NULL CHECK (type IN ('gelir', 'xerc')),
                category       TEXT NOT NULL,
                payment_method TEXT NOT NULL CHECK (payment_method IN ('nagd', 'kart')),
                date           TEXT NOT NULL,
                is_recurring   INTEGER NOT NULL DEFAULT 0,
                note           TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_user_date
                ON transactions (user_id, date);
            """
        )
        conn.commit()
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: hər sorğu üçün bağlantı verir və sonda bağlayır."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
