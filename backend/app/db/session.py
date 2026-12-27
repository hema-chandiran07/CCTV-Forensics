from sqlalchemy import Engine, create_engine

from app.config import Settings


def make_engine(settings: Settings | None = None) -> Engine:
    """Create a database engine. The address comes from the settings (.env)."""
    settings = settings or Settings()
    return create_engine(settings.database_url, pool_pre_ping=True)


def make_app_engine(settings: Settings | None = None) -> Engine:
    """Create the engine for the running API. It connects as the restricted role."""
    settings = settings or Settings()
    return create_engine(settings.app_database_url, pool_pre_ping=True)
