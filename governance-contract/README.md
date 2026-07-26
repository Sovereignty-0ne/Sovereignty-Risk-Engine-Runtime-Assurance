# Governance Contract v1.1.1

This package provides canonical SCAR hashing, payload-bound idempotency, safe SQLite migration, and append-only SQLite SCAR storage.

## Idempotency API

```python
begin(request_id, idempotency_key, payload_digest)
complete(request_id, idempotency_key, execution_id, payload_digest)
get(request_id, idempotency_key, payload_digest)
clear(request_id, idempotency_key)
```

Same key and digest replays the stored result. A different digest raises `IdempotencyConflictError`. Legacy records remain unbound until explicitly bound.

## Validation

```bash
python -m pip install -r requirements.txt
pytest -q
```
