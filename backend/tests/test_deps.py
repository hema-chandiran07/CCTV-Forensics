from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.deps import get_evidence_store, get_session
from app.config import Settings, get_settings


def test_evidence_folder_and_size_limit_have_safe_defaults() -> None:
    s = Settings()
    assert s.evidence_dir.name == "evidence"
    assert s.evidence_dir.is_absolute()
    assert s.max_upload_bytes == 4 * 1024**3


def test_settings_can_be_overridden_by_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EVIDENCE_DIR", "/somewhere/else")
    monkeypatch.setenv("MAX_UPLOAD_BYTES", "1000")
    s = Settings()
    assert s.evidence_dir == Path("/somewhere/else")
    assert s.max_upload_bytes == 1000


def test_evidence_store_uses_the_configured_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("EVIDENCE_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        assert get_evidence_store().root == tmp_path
    finally:
        get_settings.cache_clear()


def test_get_session_gives_one_session_and_closes_it() -> None:
    engine = create_engine("sqlite://")
    generator = get_session(engine)
    session = next(generator)
    assert isinstance(session, Session)
    assert next(generator, None) is None  # the request ended, the session was closed
