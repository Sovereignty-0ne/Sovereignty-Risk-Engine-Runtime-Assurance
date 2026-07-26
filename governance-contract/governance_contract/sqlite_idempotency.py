from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock

from .errors import IdempotencyConflictError
from .idempotency import IdempotencyRecord


class SQLiteIdempotencyRegistry:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)
        self._lock = RLock()
        self._memory_connection: sqlite3.Connection | None = None
        self._initialize()

    def begin(self, request_id: str, idempotency_key: str, payload_digest: str | None) -> dict:
        self._validate(request_id, idempotency_key)
        self._validate_digest(payload_digest)
        with self._lock, self._connect() as connection:
            cursor = connection.execute("""INSERT INTO idempotency_records (request_id,idempotency_key,payload_hash,status,execution_id,legacy_unbound) VALUES (?,?,?,'EXECUTION_STARTED',NULL,0) ON CONFLICT(request_id,idempotency_key) DO NOTHING""", (request_id, idempotency_key, payload_digest))
            row = self._fetch(connection, request_id, idempotency_key)
        if row is None:
            raise RuntimeError("idempotency record was not created")
        self._check_digest(row["payload_hash"], payload_digest)
        return self._record(row, cursor.rowcount == 0).to_dict()

    def complete(self, request_id: str, idempotency_key: str, execution_id: str, payload_digest: str | None) -> dict:
        self._validate(request_id, idempotency_key)
        self._validate_digest(payload_digest)
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("execution_id must be a non-empty string")
        with self._lock, self._connect() as connection:
            existing = self._fetch(connection, request_id, idempotency_key)
            if existing is not None:
                self._check_digest(existing["payload_hash"], payload_digest)
                connection.execute("UPDATE idempotency_records SET status='COMPLETED', execution_id=?, updated_at=CURRENT_TIMESTAMP WHERE request_id=? AND idempotency_key=?", (execution_id, request_id, idempotency_key))
            else:
                connection.execute("INSERT INTO idempotency_records (request_id,idempotency_key,payload_hash,status,execution_id,legacy_unbound) VALUES (?,?,?,'COMPLETED',?,0)", (request_id, idempotency_key, payload_digest, execution_id))
        return IdempotencyRecord(request_id, idempotency_key, payload_digest, "COMPLETED", execution_id).to_dict()

    def get(self, request_id: str, idempotency_key: str, payload_digest: str | None) -> dict | None:
        self._validate(request_id, idempotency_key)
        with self._lock, self._connect() as connection:
            row = self._fetch(connection, request_id, idempotency_key)
        if row is None:
            return None
        self._check_digest(row["payload_hash"], payload_digest)
        return self._record(row, True).to_dict()

    def bind_legacy(self, request_id: str, idempotency_key: str, payload_digest: str) -> dict:
        self._validate(request_id, idempotency_key)
        self._validate_digest(payload_digest)
        with self._lock, self._connect() as connection:
            row = self._fetch(connection, request_id, idempotency_key)
            if row is None:
                raise KeyError("legacy idempotency record does not exist")
            if row["payload_hash"] is not None:
                self._check_digest(row["payload_hash"], payload_digest)
            else:
                connection.execute("UPDATE idempotency_records SET payload_hash=?, legacy_unbound=0, updated_at=CURRENT_TIMESTAMP WHERE request_id=? AND idempotency_key=?", (payload_digest, request_id, idempotency_key))
        return self.get(request_id, idempotency_key, payload_digest)

    def clear(self, request_id: str, idempotency_key: str) -> None:
        self._validate(request_id, idempotency_key)
        with self._lock, self._connect() as connection:
            connection.execute("DELETE FROM idempotency_records WHERE request_id=? AND idempotency_key=?", (request_id, idempotency_key))

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS idempotency_records (request_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,payload_hash TEXT,status TEXT NOT NULL,execution_id TEXT,legacy_unbound INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(request_id,idempotency_key))""")

    def _connect(self) -> sqlite3.Connection:
        if self.database_path == ":memory:":
            if self._memory_connection is None:
                self._memory_connection = sqlite3.connect(":memory:", timeout=30, isolation_level="IMMEDIATE", check_same_thread=False)
                self._memory_connection.row_factory = sqlite3.Row
                self._memory_connection.execute("PRAGMA busy_timeout=30000")
            return self._memory_connection
        connection = sqlite3.connect(str(Path(self.database_path).expanduser()), timeout=30, isolation_level="IMMEDIATE")
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=30000")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    @staticmethod
    def _fetch(connection, request_id: str, idempotency_key: str):
        return connection.execute("SELECT request_id,idempotency_key,payload_hash,status,execution_id,legacy_unbound FROM idempotency_records WHERE request_id=? AND idempotency_key=?", (request_id, idempotency_key)).fetchone()

    @staticmethod
    def _record(row, replay: bool) -> IdempotencyRecord:
        return IdempotencyRecord(row["request_id"], row["idempotency_key"], row["payload_hash"], row["status"], row["execution_id"], replay, bool(row["legacy_unbound"]))

    @staticmethod
    def _check_digest(stored: str | None, requested: str | None) -> None:
        if stored is None:
            raise IdempotencyConflictError("legacy record is unbound; bind it before replay")
        if stored != requested:
            raise IdempotencyConflictError("idempotency key was reused with a different payload")

    @staticmethod
    def _validate_digest(value: str | None) -> None:
        if not isinstance(value, str) or not value.startswith("sha256:") or len(value) != 71:
            raise ValueError("payload_digest must be a sha256: digest")

    @staticmethod
    def _validate(request_id: str, idempotency_key: str) -> None:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string")
