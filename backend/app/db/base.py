from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Parent class of every table class. Alembic reads Base.metadata."""
