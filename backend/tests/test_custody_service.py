import ipaddress
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.custody.chain import GENESIS_HASH, compute_entry_hash, entry_fields
from app.custody.service import append_entry, get_signer
from app.custody.signing import (
    CustodySigner,
    InvalidSigningKeyError,
    generate_seed_b64,
    verify_signature,
)
from app.db.models import CustodyLog


@pytest.fixture
def signer() -> CustodySigner:
    return CustodySigner(generate_seed_b64())


def add(session: Session, signer: CustodySigner, **over: object) -> CustodyLog:
    args: dict[str, object] = {
        "action": "UPLOAD",
        "operator": "alice",
        "case_id": "CASE-1",
        "client_ip": "10.0.0.5",
        "user_agent": "pytest",
        "details": {"filename": "cam1.mp4", "size": 123},
    }
    args.update(over)
    return append_entry(session, signer, **args)  # type: ignore[arg-type]


def test_first_entry_starts_at_genesis(session: Session, signer: CustodySigner) -> None:
    row = add(session, signer)
    assert row.seq == 1
    assert row.prev_hash == GENESIS_HASH
    assert row.key_id == signer.key_id
    assert verify_signature(signer.public_key, row.entry_hash, row.signature)


def test_entries_are_linked(session: Session, signer: CustodySigner) -> None:
    rows = [add(session, signer, action="UPLOAD" if i == 0 else "HASH_VERIFIED") for i in range(5)]
    assert [r.seq for r in rows] == [1, 2, 3, 4, 5]
    for before, after in zip(rows, rows[1:], strict=False):
        assert after.prev_hash == before.entry_hash
    assert len({r.entry_hash for r in rows}) == 5


def test_stored_row_can_be_re_verified(session: Session, signer: CustodySigner) -> None:
    """Read a row back from the database and recompute its hash (what M7 will do)."""
    add(session, signer)
    second = add(session, signer, action="HASH_VERIFIED", details={"ok": True})
    session.expire_all()

    rows = session.scalars(select(CustodyLog).order_by(CustodyLog.seq)).all()
    assert len(rows) == 2
    prev = GENESIS_HASH
    for row in rows:
        fields = entry_fields(
            entry_id=row.entry_id,
            evidence_id=row.evidence_id,
            action=row.action,
            operator=row.operator,
            case_id=row.case_id,
            ts_utc=row.ts_utc,
            client_ip=str(row.client_ip) if row.client_ip else None,
            user_agent=row.user_agent,
            details=row.details or {},
            seq=row.seq,
        )
        assert row.prev_hash == prev
        assert compute_entry_hash(prev, fields) == row.entry_hash
        assert verify_signature(signer.public_key, row.entry_hash, row.signature)
        prev = row.entry_hash
    assert rows[1].entry_hash == second.entry_hash


def test_client_ip_comes_back_as_an_ip_object(session: Session, signer: CustodySigner) -> None:
    add(session, signer)
    session.expire_all()
    row = session.scalars(select(CustodyLog)).one()
    assert row.client_ip == ipaddress.ip_address("10.0.0.5")


def test_timestamp_is_stored_with_microsecond_precision(
    session: Session, signer: CustodySigner
) -> None:
    moment = datetime(2027, 1, 2, 12, 30, 45, 123456, tzinfo=UTC)
    add(session, signer, now=moment)
    session.expire_all()
    row = session.scalars(select(CustodyLog)).one()
    assert row.ts_utc == moment


def test_changing_a_stored_field_breaks_the_hash(session: Session, signer: CustodySigner) -> None:
    row = add(session, signer)
    fields = entry_fields(
        entry_id=row.entry_id,
        evidence_id=None,
        action=row.action,
        operator="mallory",  # tampered
        case_id=row.case_id,
        ts_utc=row.ts_utc,
        client_ip="10.0.0.5",
        user_agent="pytest",
        details=row.details or {},
        seq=row.seq,
    )
    assert compute_entry_hash(row.prev_hash, fields) != row.entry_hash


def test_missing_signing_key_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CUSTODY_SIGNING_KEY", "")
    get_signer.cache_clear()
    with pytest.raises(InvalidSigningKeyError):
        get_signer()
    get_signer.cache_clear()
