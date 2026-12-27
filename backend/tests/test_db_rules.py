import uuid

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError, IntegrityError

GENESIS = "0" * 64
HASH_A = "a" * 64
HASH_B = "b" * 64
HASH_C = "c" * 64


def add_evidence(db: Connection, sha256: str) -> None:
    db.execute(
        text(
            "INSERT INTO evidence (case_id, original_filename, stored_path, size_bytes, "
            "mime_type, sha256, uploaded_by) "
            "VALUES ('C1', 'a.mp4', 'x/a.mp4', 10, 'video/mp4', :sha256, 'op')"
        ),
        {"sha256": sha256},
    )


def add_log_entry(
    db: Connection, seq: int, prev_hash: str, entry_hash: str, action: str = "UPLOAD"
) -> None:
    db.execute(
        text(
            "INSERT INTO custody_log (seq, entry_id, action, operator, case_id, ts_utc, "
            "prev_hash, entry_hash, signature, key_id) "
            "VALUES (:seq, :entry_id, :action, 'op', 'C1', now(), :prev_hash, :entry_hash, "
            ":signature, 'k1')"
        ),
        {
            "seq": seq,
            "entry_id": uuid.uuid4(),
            "action": action,
            "prev_hash": prev_hash,
            "entry_hash": entry_hash,
            "signature": bytes(64),
        },
    )


def test_evidence_accepts_a_valid_row(db: Connection) -> None:
    add_evidence(db, HASH_A)
    assert db.execute(text("SELECT count(*) FROM evidence")).scalar_one() == 1


def test_evidence_refuses_duplicate_hash(db: Connection) -> None:
    add_evidence(db, HASH_A)
    with pytest.raises(IntegrityError, match="evidence_sha256_key"), db.begin_nested():
        add_evidence(db, HASH_A)


def test_evidence_refuses_malformed_hash(db: Connection) -> None:
    with pytest.raises(IntegrityError, match="ck_evidence_sha256_hex"), db.begin_nested():
        add_evidence(db, "NOT-A-HASH")


def test_custody_log_accepts_a_linked_chain(db: Connection) -> None:
    add_log_entry(db, 1, GENESIS, HASH_A)
    add_log_entry(db, 2, HASH_A, HASH_B, action="HASH_VERIFIED")
    assert db.execute(text("SELECT count(*) FROM custody_log")).scalar_one() == 2


def test_custody_log_refuses_a_fork(db: Connection) -> None:
    add_log_entry(db, 1, GENESIS, HASH_A)
    add_log_entry(db, 2, HASH_A, HASH_B)
    with pytest.raises(IntegrityError, match="custody_log_prev_hash_key"), db.begin_nested():
        add_log_entry(db, 3, HASH_A, HASH_C)


def test_custody_log_refuses_unknown_action(db: Connection) -> None:
    with pytest.raises(IntegrityError, match="ck_custody_log_action"), db.begin_nested():
        add_log_entry(db, 1, GENESIS, HASH_A, action="HACK")


@pytest.mark.parametrize(
    ("statement", "operation"),
    [
        ("UPDATE custody_log SET operator = 'evil'", "UPDATE"),
        ("DELETE FROM custody_log", "DELETE"),
        ("TRUNCATE custody_log", "TRUNCATE"),
    ],
)
def test_custody_log_is_append_only(db: Connection, statement: str, operation: str) -> None:
    add_log_entry(db, 1, GENESIS, HASH_A)
    with pytest.raises(DBAPIError, match=f"{operation} on custody_log is not allowed"):
        with db.begin_nested():
            db.execute(text(statement))
    assert db.execute(text("SELECT operator FROM custody_log")).scalar_one() == "op"


def test_log_checkpoint_is_append_only(db: Connection) -> None:
    db.execute(
        text(
            "INSERT INTO log_checkpoint (seq_upto, head_hash, signature, key_id) "
            "VALUES (1, :head_hash, :signature, 'k1')"
        ),
        {"head_hash": HASH_A, "signature": bytes(64)},
    )
    with pytest.raises(DBAPIError, match="UPDATE on log_checkpoint is not allowed"):
        with db.begin_nested():
            db.execute(text("UPDATE log_checkpoint SET key_id = 'evil'"))
