"""Reading and writing evidence rows.

This module only talks to the database. It never commits: the caller decides when the
transaction ends, so the evidence row and its custody log entries can be saved together
or not at all.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Evidence


class DuplicateEvidenceError(Exception):
    """A file with the same SHA-256 is already stored."""

    def __init__(self, existing: Evidence) -> None:
        super().__init__(f"evidence with this SHA-256 already exists: {existing.id}")
        self.existing = existing


def get_by_id(session: Session, evidence_id: uuid.UUID) -> Evidence | None:
    return session.get(Evidence, evidence_id)


def find_by_sha256(session: Session, sha256: str) -> Evidence | None:
    return session.scalar(select(Evidence).where(Evidence.sha256 == sha256))


def create_evidence(
    session: Session,
    *,
    evidence_id: uuid.UUID,
    case_id: str,
    original_filename: str,
    stored_path: str,
    size_bytes: int,
    mime_type: str,
    sha256: str,
    sha512: str | None,
    uploaded_by: str,
    client_ip: str | None,
    user_agent: str | None,
) -> Evidence:
    """Insert one evidence row.

    Raises DuplicateEvidenceError if a row with the same SHA-256 exists. The unique index
    on sha256 decides, so two uploads of the same file at the same moment cannot both win.
    """
    evidence = Evidence(
        id=evidence_id,
        case_id=case_id,
        original_filename=original_filename,
        stored_path=stored_path,
        size_bytes=size_bytes,
        mime_type=mime_type,
        sha256=sha256,
        sha512=sha512,
        uploaded_by=uploaded_by,
        client_ip=client_ip,
        user_agent=user_agent,
    )
    try:
        with session.begin_nested():  # a savepoint: a failed insert does not poison the session
            session.add(evidence)
    except IntegrityError:
        existing = find_by_sha256(session, sha256)
        if existing is None:
            raise  # some other rule failed (for example a malformed hash)
        raise DuplicateEvidenceError(existing) from None
    return evidence
