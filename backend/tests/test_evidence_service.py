import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.hashing import Digests
from app.custody.chain import GENESIS_HASH
from app.custody.signing import CustodySigner, generate_seed_b64, verify_signature
from app.db.models import CustodyLog, Evidence
from app.evidence.repository import DuplicateEvidenceError
from app.evidence.service import register_upload


@pytest.fixture
def signer() -> CustodySigner:
    return CustodySigner(generate_seed_b64())


def digests(char: str = "a") -> Digests:
    return Digests(sha256=char * 64, sha512=char * 128, size_bytes=1234)


def register(session: Session, signer: CustodySigner, d: Digests) -> uuid.UUID:
    evidence_id = uuid.uuid4()
    register_upload(
        session,
        signer,
        evidence_id=evidence_id,
        case_id="CASE-7",
        original_filename="cam1.mp4",
        stored_path="2027/01/x.mp4",
        mime_type="video/mp4",
        digests=d,
        operator="alice",
        client_ip="10.0.0.5",
        user_agent="pytest",
    )
    return evidence_id


def test_upload_writes_evidence_and_two_linked_log_entries(
    session: Session, signer: CustodySigner
) -> None:
    evidence_id = register(session, signer, digests())

    evidence = session.get(Evidence, evidence_id)
    assert evidence is not None
    assert evidence.sha256 == "a" * 64
    assert evidence.size_bytes == 1234

    rows = session.scalars(select(CustodyLog).order_by(CustodyLog.seq)).all()
    assert [r.action for r in rows] == ["UPLOAD", "HASH_VERIFIED"]
    assert all(r.evidence_id == evidence_id for r in rows)
    assert rows[0].prev_hash == GENESIS_HASH
    assert rows[1].prev_hash == rows[0].entry_hash
    assert all(verify_signature(signer.public_key, r.entry_hash, r.signature) for r in rows)


def test_log_records_the_hash_and_the_filename(session: Session, signer: CustodySigner) -> None:
    register(session, signer, digests("b"))
    upload, verified = session.scalars(select(CustodyLog).order_by(CustodyLog.seq)).all()
    assert upload.details is not None
    assert upload.details["original_filename"] == "cam1.mp4"
    assert verified.details is not None
    assert verified.details["sha256"] == "b" * 64


def test_duplicate_upload_is_rejected_and_logs_nothing_new(
    session: Session, signer: CustodySigner
) -> None:
    register(session, signer, digests("c"))
    with pytest.raises(DuplicateEvidenceError):
        register(session, signer, digests("c"))
    actions = session.scalars(select(CustodyLog.action).order_by(CustodyLog.seq)).all()
    assert list(actions) == ["UPLOAD", "HASH_VERIFIED"]


def test_a_second_file_continues_the_same_chain(session: Session, signer: CustodySigner) -> None:
    register(session, signer, digests("d"))
    register(session, signer, digests("e"))
    rows = session.scalars(select(CustodyLog).order_by(CustodyLog.seq)).all()
    assert [r.seq for r in rows] == [1, 2, 3, 4]
    for before, after in zip(rows, rows[1:], strict=False):
        assert after.prev_hash == before.entry_hash
