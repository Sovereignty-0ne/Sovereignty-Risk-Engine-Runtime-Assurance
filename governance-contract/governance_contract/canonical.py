from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

SCAR_DERIVED_FIELDS = frozenset({"evidence_hash", "signature"})


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_hash(value: Any) -> str:
    return f"sha256:{hashlib.sha256(canonical_json(value)).hexdigest()}"


def payload_hash(payload: Any) -> str:
    return canonical_hash(payload)


def canonical_scar_payload(event: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in event.items() if key not in SCAR_DERIVED_FIELDS}


def scar_hash(event: Mapping[str, Any]) -> str:
    return canonical_hash(canonical_scar_payload(event))


def verify_scar_event_hash(event: Mapping[str, Any]) -> bool:
    stored = event.get("evidence_hash")
    return isinstance(stored, str) and stored == scar_hash(event)


def verify_scar_chain(previous_event: Mapping[str, Any], current_event: Mapping[str, Any]) -> bool:
    return current_event.get("previous_hash") == scar_hash(previous_event)
