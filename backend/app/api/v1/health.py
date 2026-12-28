from typing import Annotated

import structlog
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.api.deps import get_app_engine

router = APIRouter(tags=["health"])
log = structlog.get_logger()


@router.get("/health")
def health() -> dict[str, str]:
    """The process is running."""
    return {"status": "ok"}


@router.get("/version")
def version() -> dict[str, str]:
    return {"name": "cctv-forensics-api", "version": __version__}


@router.get("/ready", response_model=None)
def ready(engine: Annotated[Engine, Depends(get_app_engine)]) -> JSONResponse:
    """The process is running AND can reach its database."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        log.warning("database_unreachable")
        return JSONResponse(
            status_code=503, content={"status": "not ready", "database": "unreachable"}
        )
    return JSONResponse(content={"status": "ready", "database": "ok"})
