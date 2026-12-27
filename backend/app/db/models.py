import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    LargeBinary,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Evidence(Base):
    """One uploaded video file and its fingerprint (SRS E.3, table evidence)."""

    __tablename__ = "evidence"
    __table_args__ = (
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_evidence_sha256_hex"),
        CheckConstraint(
            "sha512 IS NULL OR sha512 ~ '^[0-9a-f]{128}$'", name="ck_evidence_sha512_hex"
        ),
        CheckConstraint("size_bytes >= 0", name="ck_evidence_size_nonnegative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    case_id: Mapped[str] = mapped_column(Text)
    original_filename: Mapped[str] = mapped_column(Text)
    stored_path: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    mime_type: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(CHAR(64), unique=True)
    sha512: Mapped[str | None] = mapped_column(CHAR(128))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    uploaded_by: Mapped[str] = mapped_column(Text)
    client_ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="stored")


class CustodyLog(Base):
    """One entry of the tamper-evident chain of custody (SRS E.3, table custody_log).

    The table is append-only: the database refuses UPDATE, DELETE and TRUNCATE.
    """

    __tablename__ = "custody_log"
    __table_args__ = (
        CheckConstraint("seq >= 1", name="ck_custody_log_seq_positive"),
        CheckConstraint(
            "action IN ('UPLOAD', 'HASH_VERIFIED', 'VIEW', 'ANALYSIS_STARTED', "
            "'ANALYSIS_COMPLETED', 'VERIFY_INTEGRITY', 'REPORT_GENERATED', "
            "'LOG_EXPORTED', 'DOWNLOAD', 'FAILED_ACTION')",
            name="ck_custody_log_action",
        ),
        CheckConstraint("prev_hash ~ '^[0-9a-f]{64}$'", name="ck_custody_log_prev_hash_hex"),
        CheckConstraint("entry_hash ~ '^[0-9a-f]{64}$'", name="ck_custody_log_entry_hash_hex"),
        CheckConstraint("octet_length(signature) = 64", name="ck_custody_log_signature_len"),
    )

    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    entry_id: Mapped[uuid.UUID] = mapped_column(Uuid, unique=True)
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("evidence.id"))
    action: Mapped[str] = mapped_column(Text)
    operator: Mapped[str] = mapped_column(Text)
    case_id: Mapped[str] = mapped_column(Text)
    ts_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    client_ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    prev_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    entry_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    signature: Mapped[bytes] = mapped_column(LargeBinary)
    key_id: Mapped[str] = mapped_column(Text)


class LogCheckpoint(Base):
    """A signed copy of the chain head, exported so history replacement is detectable."""

    __tablename__ = "log_checkpoint"
    __table_args__ = (
        CheckConstraint("seq_upto >= 1", name="ck_log_checkpoint_seq_positive"),
        CheckConstraint("head_hash ~ '^[0-9a-f]{64}$'", name="ck_log_checkpoint_head_hash_hex"),
        CheckConstraint("octet_length(signature) = 64", name="ck_log_checkpoint_signature_len"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    seq_upto: Mapped[int] = mapped_column(BigInteger)
    head_hash: Mapped[str] = mapped_column(CHAR(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    signature: Mapped[bytes] = mapped_column(LargeBinary)
    key_id: Mapped[str] = mapped_column(Text)
    tsa_token: Mapped[bytes | None] = mapped_column(LargeBinary)
