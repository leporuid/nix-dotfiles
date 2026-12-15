"""SQLite WAL state store for muse-bridge."""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path.home() / "Library" / "Application Support" / "muse-bridge" / "state.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    idempotency_key TEXT UNIQUE,
    status TEXT NOT NULL,
    target TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    execution_context_json TEXT,
    result_json TEXT,
    error TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS steps (
    step_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    detail_json TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    kind TEXT NOT NULL,
    data_json TEXT NOT NULL,
    execution_context_json TEXT,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS handoffs (
    handoff_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    target TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    blob_sha256 TEXT,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS blobs (
    sha256 TEXT PRIMARY KEY,
    size_bytes INTEGER NOT NULL,
    path TEXT NOT NULL,
    created_at REAL NOT NULL
);
"""


class StateStore:
    """SQLite WAL state store with busy_timeout and idempotency key support."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA busy_timeout=5000;")
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self._conn.executescript(SCHEMA_SQL)
        for table in ("runs", "events"):
            cols = {
                row["name"]
                for row in self._conn.execute(f"PRAGMA table_info({table})").fetchall()
            }
            if "execution_context_json" not in cols:
                self._conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN execution_context_json TEXT"
                )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def get_run_by_idempotency_key(self, key: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM runs WHERE idempotency_key = ?",
            (key,),
        ).fetchone()
        return dict(row) if row is not None else None

    def create_run(
        self,
        *,
        target: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        status: str = "queued",
        execution_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if idempotency_key is not None:
            existing = self.get_run_by_idempotency_key(idempotency_key)
            if existing is not None:
                return existing

        now = time.time()
        run_id = str(uuid.uuid4())
        ctx_json = json.dumps(execution_context) if execution_context is not None else None
        self._conn.execute(
            """
            INSERT INTO runs (run_id, idempotency_key, status, target, payload_json, execution_context_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (run_id, idempotency_key, status, target, json.dumps(payload), ctx_json, now, now),
        )
        self._conn.execute(
            """
            INSERT INTO events (run_id, kind, data_json, execution_context_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, "run.created", json.dumps({"status": status, "target": target}), ctx_json, now),
        )
        self._conn.commit()
        return self.get_run(run_id)  # type: ignore[return-value]

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        return dict(row) if row is not None else None

    def create_handoff(
        self,
        *,
        run_id: str,
        target: str,
        payload: dict[str, Any],
        status: str = "pending",
    ) -> dict[str, Any]:
        now = time.time()
        handoff_id = str(uuid.uuid4())
        self._conn.execute(
            """
            INSERT INTO handoffs (handoff_id, run_id, target, status, payload_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (handoff_id, run_id, target, status, json.dumps(payload), now),
        )
        self._conn.commit()
        row = self._conn.execute(
            "SELECT * FROM handoffs WHERE handoff_id = ?",
            (handoff_id,),
        ).fetchone()
        return dict(row)  # type: ignore[arg-type]
