import hashlib
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import pytest

from app.custody.chain import (
    GENESIS_HASH,
    canonical_json,
    compute_entry_hash,
    entry_fields,
)


def make(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "entry_id": UUID("11111111-1111-1111-1111-111111111111"),
        "evidence_id": UUID("22222222-2222-2222-2222-222222222222"),
        "action": "UPLOAD",
        "operator": "alice",
        "case_id": "CASE-1",
        "ts_utc": datetime(2027, 1, 2, 12, 0, 0, tzinfo=UTC),
        "client_ip": "127.0.0.1",
        "user_agent": "pytest",
        "details": {"b": 2, "a": 1},
        "seq": 1,
    }
    base.update(over)
    return entry_fields(**base)


def test_canonical_json_sorts_keys_and_has_no_spaces() -> None:
    assert canonical_json({"b": 1, "a": [1, 2]}) == b'{"a":[1,2],"b":1}'


def test_key_order_does_not_change_the_hash() -> None:
    a = {"x": 1, "y": {"p": 1, "q": 2}}
    b = {"y": {"q": 2, "p": 1}, "x": 1}
    assert compute_entry_hash(GENESIS_HASH, a) == compute_entry_hash(GENESIS_HASH, b)


def test_matches_manual_sha256() -> None:
    e = make()
    expected = hashlib.sha256(bytes.fromhex(GENESIS_HASH) + canonical_json(e)).hexdigest()
    assert compute_entry_hash(GENESIS_HASH, e) == expected


def test_changing_any_field_changes_the_hash() -> None:
    h = compute_entry_hash(GENESIS_HASH, make())
    assert compute_entry_hash(GENESIS_HASH, make(operator="bob")) != h
    assert compute_entry_hash(GENESIS_HASH, make(seq=2)) != h
    assert compute_entry_hash(GENESIS_HASH, make(details={"a": 2, "b": 2})) != h


def test_changing_prev_hash_changes_the_hash() -> None:
    e = make()
    assert compute_entry_hash(GENESIS_HASH, e) != compute_entry_hash("1" * 64, e)


def test_bad_prev_hash_is_rejected() -> None:
    with pytest.raises(ValueError):
        compute_entry_hash("abc", make())


def test_missing_optional_fields_are_null() -> None:
    e = make(evidence_id=None, client_ip=None, user_agent=None)
    assert e["evidence_id"] is None
    assert b'"client_ip":null' in canonical_json(e)


def test_same_moment_in_another_timezone_gives_the_same_hash() -> None:
    ist = timezone(timedelta(hours=5, minutes=30))
    moment = datetime(2027, 1, 2, 12, 0, 0, tzinfo=UTC)
    a = make(ts_utc=moment)
    b = make(ts_utc=moment.astimezone(ist))
    assert compute_entry_hash(GENESIS_HASH, a) == compute_entry_hash(GENESIS_HASH, b)
