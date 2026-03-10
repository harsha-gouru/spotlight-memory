from __future__ import annotations

import sqlite3
from pathlib import Path


DEFAULT_DB_PATH = Path("data/memory.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    source_path TEXT,
    source_type TEXT NOT NULL DEFAULT 'manual',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memory_features (
    memory_id INTEGER NOT NULL,
    feature_key TEXT NOT NULL,
    feature_value TEXT NOT NULL,
    PRIMARY KEY (memory_id, feature_key),
    FOREIGN KEY (memory_id) REFERENCES memories(id)
);
"""


def connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def add_memory(
    title: str,
    content: str,
    source_path: str | None = None,
    source_type: str = "manual",
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    init_db(db_path)
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO memories (title, content, source_path, source_type)
            VALUES (?, ?, ?, ?)
            """,
            (title, content, source_path, source_type),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_memories(db_path: Path = DEFAULT_DB_PATH, limit: int = 20) -> list[sqlite3.Row]:
    init_db(db_path)
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            SELECT id, title, source_path, source_type, created_at
            FROM memories
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return list(cur.fetchall())


def upsert_feature(memory_id: int, key: str, value: str, db_path: Path = DEFAULT_DB_PATH) -> None:
    init_db(db_path)
    with connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO memory_features (memory_id, feature_key, feature_value)
            VALUES (?, ?, ?)
            ON CONFLICT(memory_id, feature_key)
            DO UPDATE SET feature_value = excluded.feature_value
            """,
            (memory_id, key, value),
        )
        conn.commit()
