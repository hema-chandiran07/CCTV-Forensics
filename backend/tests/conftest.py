from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.exc import OperationalError

from app.config import Settings

TEST_DB = "forensics_test"
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(scope="session")
def test_database() -> Iterator[str]:
    """Create a fresh throwaway database and migrate it. Your real data is never touched."""
    settings = Settings()
    admin_url = settings.model_copy(update={"postgres_db": "postgres"}).database_url
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as admin:
            admin.execute(text("DROP DATABASE IF EXISTS forensics_test WITH (FORCE)"))
            admin.execute(text("CREATE DATABASE forensics_test"))
    except OperationalError:
        pytest.skip("database is not running (start it with: docker compose up -d)")

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("POSTGRES_DB", TEST_DB)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")

    yield TEST_DB
    admin_engine.dispose()


@pytest.fixture
def db(test_database: str) -> Iterator[Connection]:
    """A connection inside a transaction that is rolled back after every test."""
    settings = Settings().model_copy(update={"postgres_db": test_database})
    engine = create_engine(settings.database_url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()
    engine.dispose()
