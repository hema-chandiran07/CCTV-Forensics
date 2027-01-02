import uuid
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.evidence.repository import (
    DuplicateEvidenceError,
    create_evidence,
    find_by_sha256,
    get_by_id,
)

SHA256_A = "a" * 64
SHA256_B = "b" * 64
SHA512 = "c" * 128


def _fields(**overrides: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "evidence_id": uuid.uuid4(),
        "case_id": "CASE-001",
        "original_filename": "camera3.mp4",
        "stored_path": "2027/01/x.mp4",
        "size_bytes": 1234,
        "mime_type": "video/mp4",
        "sha256": SHA256_A,
        "sha512": SHA512,
        "uploaded_by": "Officer Rao",
        "client_ip": "203.0.113.7",
        "user_agent": "pytest",
    }
    fields.update(overrides)
    return fields


def test_a_new_evidence_row_can_be_saved_and_read_back(session: Session) -> None:
    fields = _fields()
    created = create_evidence(session, **fields)
    session.refresh(created)  # re-read it from the database

    found = find_by_sha256(session, SHA256_A)
    assert found is not None
    assert found.id == fields["evidence_id"]
    assert get_by_id(session, fields["evidence_id"]) is found
    assert found.case_id == "CASE-001"
    assert found.original_filename == "camera3.mp4"
    assert found.size_bytes == 1234
    assert found.sha512 == SHA512
    assert str(found.client_ip) == "203.0.113.7"


def test_the_database_fills_in_the_upload_time_and_status(session: Session) -> None:
    created = create_evidence(session, **_fields())
    session.refresh(created)
    assert created.status == "stored"
    assert created.uploaded_at is not None


def test_an_unknown_hash_is_not_found(session: Session) -> None:
    assert find_by_sha256(session, SHA256_B) is None
    assert get_by_id(session, uuid.uuid4()) is None


def test_the_same_file_twice_is_reported_as_a_duplicate(session: Session) -> None:
    first_id = uuid.uuid4()
    create_evidence(session, **_fields(evidence_id=first_id))

    with pytest.raises(DuplicateEvidenceError) as caught:
        create_evidence(session, **_fields(evidence_id=uuid.uuid4(), case_id="CASE-999"))

    assert caught.value.existing.id == first_id
    # The session is still healthy afterwards, and still holds only the first row.
    assert find_by_sha256(session, SHA256_A) is not None


def test_a_malformed_hash_is_refused_but_not_called_a_duplicate(session: Session) -> None:
    with pytest.raises(IntegrityError):
        create_evidence(session, **_fields(sha256="not-a-hash"))


def test_sha512_and_client_details_are_optional(session: Session) -> None:
    created = create_evidence(session, **_fields(sha512=None, client_ip=None, user_agent=None))
    session.refresh(created)
    assert created.sha512 is None
    assert created.client_ip is None


def test_the_restricted_runtime_role_can_save_and_read_evidence(app_session: Session) -> None:
    assert app_session.scalar(text("SELECT current_user")) == "forensics_app"

    created = create_evidence(app_session, **_fields())
    app_session.refresh(created)

    assert find_by_sha256(app_session, SHA256_A) is not None
    assert created.status == "stored"
