from __future__ import annotations

from dataclasses import asdict, dataclass, field
from threading import RLock

from .errors import IdempotencyConflictError


@dataclass(frozen=True)
class IdempotencyRecord:
    request_id: str
    idempotency_key: str
    payload_hash: str | None
    status: str
    execution_id: str | None = None
    replay: bool = False
    legacy_unbound: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class IdempotencyRegistry:
    records: dict[tuple[str, str], IdempotencyRecord] = field(default_factory=dict)
    _lock: RLock = field(default_factory=RLock, repr=False)

    def begin(self, request_id: str, idempotency_key: str, payload_digest: str | None) -> dict:
        self._validate(request_id, idempotency_key)
        key = (request_id, idempotency_key)
        with self._lock:
            existing = self.records.get(key)
            if existing is not None:
                self._check_digest(existing, payload_digest)
                return IdempotencyRecord(**{**existing.to_dict(), "replay": True}).to_dict()
            self._validate_digest(payload_digest)
            record = IdempotencyRecord(request_id, idempotency_key, payload_digest, "EXECUTION_STARTED")
            self.records[key] = record
            return record.to_dict()

    def complete(self, request_id: str, idempotency_key: str, execution_id: str, payload_digest: str | None) -> dict:
        self._validate(request_id, idempotency_key)
        self._validate_digest(payload_digest)
        key = (request_id, idempotency_key)
        with self._lock:
            existing = self.records.get(key)
            if existing is not None:
                self._check_digest(existing, payload_digest)
            record = IdempotencyRecord(request_id, idempotency_key, payload_digest, "COMPLETED", execution_id)
            self.records[key] = record
            return record.to_dict()

    def get(self, request_id: str, idempotency_key: str, payload_digest: str | None) -> dict | None:
        self._validate(request_id, idempotency_key)
        with self._lock:
            existing = self.records.get((request_id, idempotency_key))
        if existing is None:
            return None
        self._check_digest(existing, payload_digest)
        return IdempotencyRecord(**{**existing.to_dict(), "replay": True}).to_dict()

    def bind_legacy(self, request_id: str, idempotency_key: str, payload_digest: str) -> dict:
        self._validate(request_id, idempotency_key)
        self._validate_digest(payload_digest)
        key = (request_id, idempotency_key)
        with self._lock:
            existing = self.records.get(key)
            if existing is None:
                raise KeyError("legacy idempotency record does not exist")
            if existing.payload_hash is not None:
                self._check_digest(existing, payload_digest)
                return existing.to_dict()
            bound = IdempotencyRecord(existing.request_id, existing.idempotency_key, payload_digest, existing.status, existing.execution_id)
            self.records[key] = bound
            return bound.to_dict()

    def clear(self, request_id: str, idempotency_key: str) -> None:
        self._validate(request_id, idempotency_key)
        with self._lock:
            self.records.pop((request_id, idempotency_key), None)

    @staticmethod
    def _check_digest(existing: IdempotencyRecord, requested: str | None) -> None:
        if existing.payload_hash is None:
            raise IdempotencyConflictError("legacy record is unbound; bind it before replay")
        if requested != existing.payload_hash:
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
