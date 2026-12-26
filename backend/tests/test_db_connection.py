import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db.session import make_engine


def test_can_connect_to_database() -> None:
    engine = make_engine()
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
    except OperationalError:
        pytest.skip("database is not running (start it with: docker compose up -d)")
