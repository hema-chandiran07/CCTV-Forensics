from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.config import Settings

TEST_DB = "forensics_test"
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(scope="session")
def test_database() -> Iterator[str]:
    """Create a fresh throwaway database and migrate it. Your real data is never touched."""
    settings = Settings()
    assert settings.app_db_password.isalnum(), "APP_DB_PASSWORD must be letters and digits only"
    admin_url = settings.model_copy(update={"postgres_db": "postgres"}).database_url
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as admin:
            admin.execute(text("DROP DATABASE IF EXISTS forensics_test WITH (FORCE)"))
            admin.execute(text("CREATE DATABASE forensics_test"))
            role_exists = admin.execute(
                text("SELECT 1 FROM pg_roles WHERE rolname = 'forensics_app'")
            ).scalar()
            if not role_exists:
                admin.execute(
                    text(f"CREATE ROLE forensics_app LOGIN PASSWORD '{settings.app_db_password}'")
                )
    except OperationalError:
        pytest.skip("database is not running (start it with: docker compose up -d)")

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("POSTGRES_DB", TEST_DB)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")

    yield TEST_DB
    admin_engine.dispose()


def _rolled_back_connection(url: str) -> Iterator[Connection]:
    engine = create_engine(url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()
    engine.dispose()


@pytest.fixture
def db(test_database: str) -> Iterator[Connection]:
    """Owner connection (can do everything), rolled back after every test."""
    settings = Settings().model_copy(update={"postgres_db": test_database})
    yield from _rolled_back_connection(settings.database_url)


@pytest.fixture
def app_db(test_database: str) -> Iterator[Connection]:
    """Connection as the restricted runtime role, rolled back after every test."""
    settings = Settings().model_copy(update={"postgres_db": test_database})
    yield from _rolled_back_connection(settings.app_database_url)


@pytest.fixture
def session(db: Connection) -> Iterator[Session]:
    """An ORM session as the owner. Everything it does is rolled back after the test."""
    with Session(bind=db, join_transaction_mode="create_savepoint") as s:
        yield s


@pytest.fixture
def app_session(app_db: Connection) -> Iterator[Session]:
    """An ORM session as the restricted runtime role (what the real API uses)."""
    with Session(bind=app_db, join_transaction_mode="create_savepoint") as s:
        yield s
