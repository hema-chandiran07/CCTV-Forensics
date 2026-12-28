from functools import lru_cache

from sqlalchemy import Engine

from app.db.session import make_app_engine


@lru_cache(maxsize=1)
def get_app_engine() -> Engine:
    """One shared engine for the running API, connecting as the restricted role."""
    return make_app_engine()
