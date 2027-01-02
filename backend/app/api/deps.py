from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.storage import EvidenceStore
from app.db.session import make_app_engine


@lru_cache(maxsize=1)
def get_app_engine() -> Engine:
    """One shared engine for the running API, connecting as the restricted role."""
    return make_app_engine()


def get_session(engine: Annotated[Engine, Depends(get_app_engine)]) -> Iterator[Session]:
    """One database session per request. The endpoint commits; an error rolls back."""
    with Session(engine) as session:
        yield session


def get_evidence_store() -> EvidenceStore:
    """The folder where evidence files are kept."""
    return EvidenceStore(get_settings().evidence_dir)
