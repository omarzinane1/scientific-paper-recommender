import logging
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.errors import install_exception_handlers
from app.db.engine import create_engine_for
from app.db.seed import seed_papers
from app.middleware.request_context import RequestContextMiddleware
from app.utils.time import utcnow


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logger = logging.getLogger("spr.backend")

    docs_url = None if settings.is_production else "/docs"
    openapi_url = None if settings.is_production else "/openapi.json"

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=None,
        openapi_url=openapi_url,
    )
    app.state.settings = settings
    app.state.logger = logger
    app.state.engine = create_engine_for(settings)
    app.state.session_factory = sessionmaker(
        bind=app.state.engine,
        autoflush=False,
        expire_on_commit=False,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.app_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)

    install_exception_handlers(app, settings)
    app.include_router(api_router, prefix=settings.api_prefix)

    @app.on_event("startup")
    def seed() -> None:
        # shortcut: seed runs on every process start; no-op after first insert.
        db = app.state.session_factory()
        try:
            seed_papers(db)
        finally:
            db.close()

    @app.get("/health/ready", include_in_schema=False)
    def readiness(request: Request) -> JSONResponse:
        try:
            with request.app.state.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception:
            logger.exception("readiness check failed")
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        return JSONResponse(
            status_code=200,
            content={
                "status": "ready",
                "checked_at": datetime.isoformat(utcnow()),
            },
        )

    return app


app = create_app()
