import sqlite3
from pathlib import Path

DB_PATH = Path("runtime/data.db")
SCHEMA_PATH = Path("storage/schema.sql")

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    conn.execute("PRAGMA journal_mode=WAL")   # ← agregar esto
    conn.execute("PRAGMA synchronous=NORMAL") # más rápido con WAL
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()
