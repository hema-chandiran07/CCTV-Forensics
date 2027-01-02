"""Hash-chain maths for the custody log (SRS E.4). Pure functions: no database here."""

import hashlib
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import rfc8785

GENESIS_HASH = "0" * 64


def canonical_json(entry: Mapping[str, Any]) -> bytes:
    """RFC 8785 canonical JSON: the same entry always gives the same bytes."""
    return rfc8785.dumps(dict(entry))


def compute_entry_hash(prev_hash: str, entry: Mapping[str, Any]) -> str:
    """entry_hash = SHA256(bytes.fromhex(prev_hash) || canonical_json(entry))."""
    if len(prev_hash) != 64:
        raise ValueError("prev_hash must be 64 hex characters")
    data = bytes.fromhex(prev_hash) + canonical_json(entry)
    return hashlib.sha256(data).hexdigest()


def entry_fields(
    *,
    entry_id: UUID,
    evidence_id: UUID | None,
    action: str,
    operator: str,
    case_id: str | None,
    ts_utc: datetime,
    client_ip: str | None,
    user_agent: str | None,
    details: Mapping[str, Any],
    seq: int,
) -> dict[str, Any]:
    """The exact set of fields that are hashed, with JSON-safe values."""
    return {
        "entry_id": str(entry_id),
        "evidence_id": str(evidence_id) if evidence_id else None,
        "action": action,
        "operator": operator,
        "case_id": case_id,
        "ts_utc": ts_utc.astimezone(UTC).isoformat(timespec="microseconds"),
        "client_ip": client_ip,
        "user_agent": user_agent,
        "details": dict(details),
        "seq": seq,
    }
