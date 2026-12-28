from fastapi import FastAPI

from app.api.v1 import health
from app.core.logging import configure_logging
from app.core.middleware import RequestIdMiddleware, unhandled_exception_handler


def create_app() -> FastAPI:
    configure_logging()
    application = FastAPI(title="CCTV Forensics API")
    application.add_middleware(RequestIdMiddleware)
    application.add_exception_handler(Exception, unhandled_exception_handler)
    application.include_router(health.router, prefix="/api/v1")
    return application


app = create_app()
