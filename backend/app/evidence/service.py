"""Registering an upload: the evidence row and its first custody entries, as one unit."""

import uuid

from sqlalchemy.orm import Session

from app.core.hashing import Digests
from app.custody.service import append_entry
from app.custody.signing import CustodySigner
from app.db.models import Evidence
from app.evidence.repository import create_evidence


def register_upload(
    session: Session,
    signer: CustodySigner,
    *,
    evidence_id: uuid.UUID,
    case_id: str,
    original_filename: str,
    stored_path: str,
    mime_type: str,
    digests: Digests,
    operator: str,
    client_ip: str | None,
    user_agent: str | None,
) -> Evidence:
    """Insert the evidence row, then log UPLOAD and HASH_VERIFIED (FR-COC-01).

    Call this only after the file is stored and its re-hash matched (EvidenceStore.commit),
    because HASH_VERIFIED claims exactly that. Nothing is committed here: the caller commits,
    so the row and both log entries are saved together or not at all.

    Raises DuplicateEvidenceError (before any log entry is written) if this SHA-256 exists.
    """
    evidence = create_evidence(
        session,
        evidence_id=evidence_id,
        case_id=case_id,
        original_filename=original_filename,
        stored_path=stored_path,
        size_bytes=digests.size_bytes,
        mime_type=mime_type,
        sha256=digests.sha256,
        sha512=digests.sha512,
        uploaded_by=operator,
        client_ip=client_ip,
        user_agent=user_agent,
    )

    def log(action: str, details: dict[str, object]) -> None:
        append_entry(
            session,
            signer,
            action=action,
            operator=operator,
            case_id=case_id,
            evidence_id=evidence_id,
            client_ip=client_ip,
            user_agent=user_agent,
            details=details,
        )

    log(
        "UPLOAD",
        {
            "original_filename": original_filename,
            "stored_path": stored_path,
            "size_bytes": digests.size_bytes,
            "mime_type": mime_type,
        },
    )
    log(
        "HASH_VERIFIED",
        {
            "sha256": digests.sha256,
            "sha512": digests.sha512,
            "size_bytes": digests.size_bytes,
            "check": "re-hashed stored file, matched the hash computed during upload",
        },
    )
    return evidence
