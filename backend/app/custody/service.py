"""Custody log writer: one signed, hash-chained entry per call (SRS E.4, FR-COC-01..03)."""

import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import Settings
from app.custody.chain import GENESIS_HASH, compute_entry_hash, entry_fields
from app.custody.signing import CustodySigner
from app.db.models import CustodyLog

# Any fixed number works. Every writer asks for this same lock, so appends run one at a time.
CUSTODY_LOCK_KEY = 7_400_001


@lru_cache
def get_signer() -> CustodySigner:
    """The signer built from CUSTODY_SIGNING_KEY. Raises if the key is missing or bad."""
    return CustodySigner(Settings().custody_signing_key)


def append_entry(
    session: Session,
    signer: CustodySigner,
    *,
    action: str,
    operator: str,
    case_id: str,
    evidence_id: uuid.UUID | None = None,
    client_ip: str | None = None,
    user_agent: str | None = None,
    details: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> CustodyLog:
    """Add the next entry to the chain. The caller commits, so the entry and the action it
    records (for example the evidence row) succeed or fail together.

    The lock lasts until the surrounding transaction ends, so two requests can never both
    read the same chain head and fork the chain.
    """
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": CUSTODY_LOCK_KEY})

    head = session.execute(
        select(CustodyLog.seq, CustodyLog.entry_hash).order_by(CustodyLog.seq.desc()).limit(1)
    ).first()
    seq = head.seq + 1 if head else 1
    prev_hash = head.entry_hash if head else GENESIS_HASH

    entry_id = uuid.uuid4()
    ts_utc = now or datetime.now(UTC)
    fields = entry_fields(
        entry_id=entry_id,
        evidence_id=evidence_id,
        action=action,
        operator=operator,
        case_id=case_id,
        ts_utc=ts_utc,
        client_ip=client_ip,
        user_agent=user_agent,
        details=details or {},
        seq=seq,
    )
    entry_hash = compute_entry_hash(prev_hash, fields)

    row = CustodyLog(
        seq=seq,
        entry_id=entry_id,
        evidence_id=evidence_id,
        action=action,
        operator=operator,
        case_id=case_id,
        ts_utc=ts_utc,
        client_ip=client_ip,
        user_agent=user_agent,
        details=dict(details or {}),
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        signature=signer.sign(entry_hash),
        key_id=signer.key_id,
    )
    session.add(row)
    session.flush()
    return row
