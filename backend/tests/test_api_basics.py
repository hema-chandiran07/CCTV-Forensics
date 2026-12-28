import json
import tomllib
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import __version__
from app.api.deps import get_app_engine
from app.config import Settings
from app.core.middleware import REQUEST_ID_HEADER
from app.main import create_app

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


@pytest.fixture
def application() -> Iterator[FastAPI]:
    application = create_app()
    yield application
    application.dependency_overrides.clear()


def test_version_matches_pyproject(application: FastAPI) -> None:
    response = TestClient(application).get("/api/v1/version")
    assert response.status_code == 200
    assert response.json()["version"] == __version__
    assert tomllib.loads(PYPROJECT.read_text())["project"]["version"] == __version__


def test_every_response_has_a_request_id(application: FastAPI) -> None:
    response = TestClient(application).get("/api/v1/health")
    assert len(response.headers[REQUEST_ID_HEADER]) == 32


def test_a_valid_incoming_request_id_is_kept(application: FastAPI) -> None:
    response = TestClient(application).get("/api/v1/health", headers={REQUEST_ID_HEADER: "abc-123"})
    assert response.headers[REQUEST_ID_HEADER] == "abc-123"


def test_a_suspicious_request_id_is_replaced(application: FastAPI) -> None:
    response = TestClient(application).get(
        "/api/v1/health", headers={REQUEST_ID_HEADER: "bad id with spaces"}
    )
    assert response.headers[REQUEST_ID_HEADER] != "bad id with spaces"
    assert len(response.headers[REQUEST_ID_HEADER]) == 32


def test_requests_are_logged_as_json_with_the_request_id(
    application: FastAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    TestClient(application).get("/api/v1/health", headers={REQUEST_ID_HEADER: "log-me"})
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert line["event"] == "request"
    assert line["request_id"] == "log-me"
    assert line["path"] == "/api/v1/health"
    assert line["status"] == 200


def test_unhandled_errors_return_a_safe_500(
    application: FastAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    @application.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    response = TestClient(application, raise_server_exceptions=False).get("/boom")
    assert response.status_code == 500
    assert response.json()["detail"] == "Internal server error"
    assert "secret internal detail" not in response.text
    assert response.json()["request_id"] == response.headers[REQUEST_ID_HEADER]
    logged = capsys.readouterr().out
    assert "secret internal detail" in logged  # the details go to the log, not to the caller


def test_ready_when_the_database_answers(application: FastAPI, test_database: str) -> None:
    settings = Settings().model_copy(update={"postgres_db": test_database})
    application.dependency_overrides[get_app_engine] = lambda: create_engine(
        settings.app_database_url
    )
    response = TestClient(application).get("/api/v1/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_not_ready_when_the_database_is_unreachable(application: FastAPI) -> None:
    broken = create_engine(
        "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none", connect_args={"connect_timeout": 2}
    )
    application.dependency_overrides[get_app_engine] = lambda: broken
    response = TestClient(application).get("/api/v1/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "not ready", "database": "unreachable"}
