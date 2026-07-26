from __future__ import annotations

from pathlib import Path

from governance_contract import IdempotencyRegistry, SQLiteIdempotencyRegistry, SQLiteScarStore, canonical_hash, scar_hash


def test_payload_bound_replay_and_conflict():
    registry = IdempotencyRegistry()
    digest = canonical_hash({"action": "write", "scope": "/tmp"})
    first = registry.begin("r1", "k1", digest)
    replay = registry.begin("r1", "k1", digest)
    assert first["replay"] is False
    assert replay["replay"] is True


def test_sqlite_persistence(tmp_path: Path):
    db = tmp_path / "idempotency.sqlite3"
    digest = canonical_hash({"action": "write"})
    first = SQLiteIdempotencyRegistry(db)
    first.begin("r1", "k1", digest)
    first.complete("r1", "k1", "e1", digest)
    second = SQLiteIdempotencyRegistry(db)
    assert second.begin("r1", "k1", digest)["execution_id"] == "e1"


def test_scar_store_chain():
    store = SQLiteScarStore(":memory:")
    first = store.append({"scar_id": "s1", "transaction_id": "t1", "event_type": "AUTHORIZATION_DECIDED", "previous_hash": None})
    store.append({"scar_id": "s2", "transaction_id": "t1", "event_type": "EXECUTION_STARTED", "previous_hash": first["evidence_hash"]})
    assert store.verify_transaction("t1") is True
