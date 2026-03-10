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
    source_hash TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memory_features (
    memory_id INTEGER NOT NULL,
    feature_key TEXT NOT NULL,
    feature_value TEXT NOT NULL,
    PRIMARY KEY (memory_id, feature_key),
    FOREIGN KEY (memory_id) REFERENCES memories(id)
);

CREATE TABLE IF NOT EXISTS memory_embeddings (
    memory_id INTEGER NOT NULL,
    provider TEXT NOT NULL,
    dims INTEGER NOT NULL,
    vector_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (memory_id, provider),
    FOREIGN KEY (memory_id) REFERENCES memories(id)
);
"""

MIGRATIONS = (
    "ALTER TABLE memories ADD COLUMN source_hash TEXT",
)


def connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        _run_migrations(conn)
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_memories_source
            ON memories(source_path, source_type)
            """
        )
        conn.commit()


def _run_migrations(conn: sqlite3.Connection) -> None:
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(memories)")
    }
    if "source_hash" not in columns:
        for statement in MIGRATIONS:
            conn.execute(statement)


def add_memory(
    title: str,
    content: str,
    source_path: str | None = None,
    source_type: str = "manual",
    source_hash: str | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    init_db(db_path)
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO memories (title, content, source_path, source_type, source_hash)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title, content, source_path, source_type, source_hash),
        )
        conn.commit()
        return int(cur.lastrowid)


def upsert_memory(
    title: str,
    content: str,
    source_path: str,
    source_type: str,
    source_hash: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[int, bool]:
    init_db(db_path)
    with connect(db_path) as conn:
        existing = conn.execute(
            """
            SELECT id, source_hash
            FROM memories
            WHERE source_path = ? AND source_type = ?
            """,
            (source_path, source_type),
        ).fetchone()

        if existing is None:
            cur = conn.execute(
                """
                INSERT INTO memories (title, content, source_path, source_type, source_hash)
                VALUES (?, ?, ?, ?, ?)
                """,
                (title, content, source_path, source_type, source_hash),
            )
            conn.commit()
            return int(cur.lastrowid), True

        conn.execute(
            """
            UPDATE memories
            SET title = ?, content = ?, source_hash = ?
            WHERE id = ?
            """,
            (title, content, source_hash, int(existing["id"])),
        )
        conn.commit()
        return int(existing["id"]), False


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


def fetch_all_memories(db_path: Path = DEFAULT_DB_PATH) -> list[sqlite3.Row]:
    init_db(db_path)
    with connect(db_path) as conn:
        return list(
            conn.execute(
                """
                SELECT id, title, content, source_path, source_type, source_hash, created_at
                FROM memories
                ORDER BY id DESC
                """
            ).fetchall()
        )


def get_memory(memory_id: int, db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Row | None:
    init_db(db_path)
    with connect(db_path) as conn:
        return conn.execute(
            """
            SELECT id, title, content, source_path, source_type, source_hash, created_at
            FROM memories
            WHERE id = ?
            """,
            (memory_id,),
        ).fetchone()


def list_features(memory_id: int, db_path: Path = DEFAULT_DB_PATH) -> list[sqlite3.Row]:
    init_db(db_path)
    with connect(db_path) as conn:
        return list(
            conn.execute(
                """
                SELECT feature_key, feature_value
                FROM memory_features
                WHERE memory_id = ?
                ORDER BY feature_key ASC
                """,
                (memory_id,),
            ).fetchall()
        )


def feature_map_for_memory(memory_id: int, db_path: Path = DEFAULT_DB_PATH) -> dict[str, str]:
    rows = list_features(memory_id, db_path=db_path)
    return {str(row["feature_key"]): str(row["feature_value"]) for row in rows}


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


def upsert_embedding(
    memory_id: int,
    provider: str,
    dims: int,
    vector_json: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> None:
    init_db(db_path)
    with connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO memory_embeddings (memory_id, provider, dims, vector_json)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(memory_id, provider)
            DO UPDATE SET dims = excluded.dims, vector_json = excluded.vector_json, updated_at = CURRENT_TIMESTAMP
            """,
            (memory_id, provider, dims, vector_json),
        )
        conn.commit()


def get_embedding(memory_id: int, provider: str, db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Row | None:
    init_db(db_path)
    with connect(db_path) as conn:
        return conn.execute(
            """
            SELECT memory_id, provider, dims, vector_json, updated_at
            FROM memory_embeddings
            WHERE memory_id = ? AND provider = ?
            """,
            (memory_id, provider),
        ).fetchone()
