import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.hashing import hash_file
from app.core.storage import EvidenceStore, WriteVerificationError, safe_extension

WHEN = datetime(2027, 1, 2, 12, 0, tzinfo=UTC)


def _received(store: EvidenceStore, data: bytes) -> Path:
    path = store.incoming_path()
    path.write_bytes(data)
    return path


def test_commit_moves_the_file_to_year_month_uuid(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    data = b"pretend this is a video"
    temp = _received(store, data)
    evidence_id = uuid.uuid4()

    relative = store.commit(temp, evidence_id, "mp4", hash_file(temp).sha256, now=WHEN)

    assert relative == f"2027/01/{evidence_id}.mp4"
    assert store.resolve(relative).read_bytes() == data
    assert not temp.exists()


def test_stored_file_is_read_only(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    temp = _received(store, b"data")

    relative = store.commit(temp, uuid.uuid4(), "mp4", hash_file(temp).sha256)

    mode = store.resolve(relative).stat().st_mode
    assert mode & 0o222 == 0  # nobody has write permission


def test_wrong_hash_deletes_the_stored_copy(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    temp = _received(store, b"data")
    evidence_id = uuid.uuid4()

    with pytest.raises(WriteVerificationError):
        store.commit(temp, evidence_id, "mp4", "0" * 64, now=WHEN)

    assert not (tmp_path / f"2027/01/{evidence_id}.mp4").exists()


def test_existing_evidence_is_never_overwritten(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    evidence_id = uuid.uuid4()
    first = _received(store, b"original")
    store.commit(first, evidence_id, "mp4", hash_file(first).sha256, now=WHEN)

    second = _received(store, b"impostor")
    with pytest.raises(FileExistsError):
        store.commit(second, evidence_id, "mp4", hash_file(second).sha256, now=WHEN)

    assert (tmp_path / f"2027/01/{evidence_id}.mp4").read_bytes() == b"original"


def test_commit_refuses_an_unsafe_extension(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    temp = _received(store, b"data")
    with pytest.raises(ValueError):
        store.commit(temp, uuid.uuid4(), "mp4/../x", hash_file(temp).sha256)


def test_incoming_paths_are_unique_and_inside_the_store(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    first, second = store.incoming_path(), store.incoming_path()
    assert first != second
    assert first.parent == tmp_path / ".incoming"
    assert first.parent.is_dir()
    assert not first.exists()  # only the path is reserved, not the file


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("clip.MP4", "mp4"),
        ("camera 3 night.avi", "avi"),
        ("archive.tar.gz", "gz"),
        ("noextension", "bin"),
        ("../../etc/passwd", "bin"),
        ("evil.mp4;rm -rf", "bin"),
        ("way.toolongextension", "bin"),
        ("", "bin"),
    ],
)
def test_safe_extension(filename: str, expected: str) -> None:
    assert safe_extension(filename) == expected


def test_resolve_accepts_files_inside_and_refuses_escapes(tmp_path: Path) -> None:
    store = EvidenceStore(tmp_path)
    assert store.resolve("2027/01/a.mp4") == tmp_path.resolve() / "2027" / "01" / "a.mp4"
    with pytest.raises(ValueError):
        store.resolve("../outside.mp4")
    with pytest.raises(ValueError):
        store.resolve("2027/../../outside.mp4")
