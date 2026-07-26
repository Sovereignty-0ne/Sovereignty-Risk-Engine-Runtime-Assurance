from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .version import CONTRACT_VERSION


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}


def migrate_idempotency_database(database_path: str | Path, *, create_backup: bool = True) -> dict:
    path = Path(database_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if path.exists() and path.stat().st_size and create_backup:
        backup = path.with_name(path.name + ".backup-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        shutil.copy2(path, backup)
    connection = sqlite3.connect(str(path), timeout=30, isolation_level=None)
    try:
        connection.execute("PRAGMA busy_timeout=30000")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("CREATE TABLE IF NOT EXISTS governance_metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        connection.execute("""CREATE TABLE IF NOT EXISTS idempotency_records (request_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,payload_hash TEXT,status TEXT NOT NULL,execution_id TEXT,legacy_unbound INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(request_id,idempotency_key))""")
        columns = _columns(connection, "idempotency_records")
        required = {"request_id", "idempotency_key", "payload_hash", "status", "execution_id", "legacy_unbound", "created_at", "updated_at"}
        if "payload_hash" not in columns:
            connection.execute("ALTER TABLE idempotency_records ADD COLUMN payload_hash TEXT")
        if "legacy_unbound" not in columns:
            connection.execute("ALTER TABLE idempotency_records ADD COLUMN legacy_unbound INTEGER NOT NULL DEFAULT 0")
        if "created_at" not in columns:
            connection.execute("ALTER TABLE idempotency_records ADD COLUMN created_at TEXT")
        if "updated_at" not in columns:
            connection.execute("ALTER TABLE idempotency_records ADD COLUMN updated_at TEXT")
        now = _timestamp()
        connection.execute("UPDATE idempotency_records SET created_at=COALESCE(created_at,?),updated_at=COALESCE(updated_at,?)", (now, now))
        connection.execute("UPDATE idempotency_records SET legacy_unbound=1 WHERE payload_hash IS NULL")
        actual = _columns(connection, "idempotency_records")
        missing = required - actual
        if missing:
            raise RuntimeError("migration validation failed: " + ", ".join(sorted(missing)))
        legacy = connection.execute("SELECT COUNT(*) FROM idempotency_records WHERE payload_hash IS NULL OR legacy_unbound=1").fetchone()[0]
        connection.execute("INSERT INTO governance_metadata(key,value) VALUES('schema_version',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (CONTRACT_VERSION,))
        connection.execute("INSERT INTO governance_metadata(key,value) VALUES('migrated_at',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (now,))
        connection.execute("COMMIT")
        return {"database_path": str(path), "backup_path": str(backup) if backup else None, "to_version": CONTRACT_VERSION, "legacy_unbound_records": legacy, "changed": True}
    except Exception:
        try:
            connection.execute("ROLLBACK")
        finally:
            connection.close()
        if backup:
            shutil.copy2(backup, path)
        raise
    else:
        connection.close()
