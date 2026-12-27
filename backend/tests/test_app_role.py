import uuid

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

GENESIS = "0" * 64
HASH_A = "a" * 64


def add_evidence(db: Connection) -> None:
    db.execute(
        text(
            "INSERT INTO evidence (case_id, original_filename, stored_path, size_bytes, "
            "mime_type, sha256, uploaded_by) "
            "VALUES ('C1', 'a.mp4', 'x/a.mp4', 10, 'video/mp4', :sha256, 'op')"
        ),
        {"sha256": HASH_A},
    )


def add_log_entry(db: Connection) -> None:
    db.execute(
        text(
            "INSERT INTO custody_log (seq, entry_id, action, operator, case_id, ts_utc, "
            "prev_hash, entry_hash, signature, key_id) "
            "VALUES (1, :entry_id, 'UPLOAD', 'op', 'C1', now(), :prev, :entry, :sig, 'k1')"
        ),
        {"entry_id": uuid.uuid4(), "prev": GENESIS, "entry": HASH_A, "sig": bytes(64)},
    )


def test_app_role_is_not_a_superuser(app_db: Connection) -> None:
    row = app_db.execute(
        text("SELECT current_user, usesuper FROM pg_user WHERE usename = current_user")
    ).one()
    assert row.current_user == "forensics_app"
    assert row.usesuper is False


def test_app_role_can_add_and_read_evidence_and_log(app_db: Connection) -> None:
    add_evidence(app_db)
    add_log_entry(app_db)
    assert app_db.execute(text("SELECT count(*) FROM evidence")).scalar_one() == 1
    assert app_db.execute(text("SELECT count(*) FROM custody_log")).scalar_one() == 1


def test_app_role_can_update_only_the_evidence_status(app_db: Connection) -> None:
    add_evidence(app_db)
    app_db.execute(text("UPDATE evidence SET status = 'analysing'"))
    with pytest.raises(DBAPIError, match="permission denied"), app_db.begin_nested():
        app_db.execute(text("UPDATE evidence SET sha256 = repeat('b', 64)"))


def test_app_role_cannot_delete_evidence(app_db: Connection) -> None:
    add_evidence(app_db)
    with pytest.raises(DBAPIError, match="permission denied"), app_db.begin_nested():
        app_db.execute(text("DELETE FROM evidence"))


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE custody_log SET operator = 'evil'",
        "DELETE FROM custody_log",
        "TRUNCATE custody_log",
    ],
)
def test_app_role_cannot_change_the_custody_log(app_db: Connection, statement: str) -> None:
    add_log_entry(app_db)
    with pytest.raises(DBAPIError, match="permission denied"), app_db.begin_nested():
        app_db.execute(text(statement))


def test_app_role_cannot_switch_the_triggers_off(app_db: Connection) -> None:
    with pytest.raises(DBAPIError, match="must be owner"), app_db.begin_nested():
        app_db.execute(text("ALTER TABLE custody_log DISABLE TRIGGER USER"))


def test_app_role_cannot_drop_the_log(app_db: Connection) -> None:
    with pytest.raises(DBAPIError, match="must be owner"), app_db.begin_nested():
        app_db.execute(text("DROP TABLE custody_log"))


def test_app_role_can_add_a_checkpoint(app_db: Connection) -> None:
    app_db.execute(
        text(
            "INSERT INTO log_checkpoint (seq_upto, head_hash, signature, key_id) "
            "VALUES (1, :head_hash, :signature, 'k1')"
        ),
        {"head_hash": HASH_A, "signature": bytes(64)},
    )
    with pytest.raises(DBAPIError, match="permission denied"), app_db.begin_nested():
        app_db.execute(text("DELETE FROM log_checkpoint"))
