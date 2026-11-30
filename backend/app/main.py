"""FastAPI application factory and model lifecycle management."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .model_loader import ModelArtifactError, ModelBundle, load_model_bundle
from .routes.health import router as health_router
from .routes.metadata import router as metadata_router
from .routes.prediction import router as prediction_router

logger = logging.getLogger(__name__)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    """Build an app with one model load per lifespan/startup."""
    resolved_settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.model_bundle = None
        try:
            app.state.model_bundle = load_model_bundle(resolved_settings)
        except ModelArtifactError:
            logger.exception("Model artifacts could not be loaded; API is degraded")
        yield
        app.state.model_bundle = None

    application = FastAPI(
        title="Network Intrusion Detection API",
        description="Prediction API for the selected CICIDS2017 Random Forest model.",
        version="1.0.0",
        lifespan=lifespan,
    )

    @application.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors: List[Dict[str, object]] = [
            {
                "loc": list(error["loc"]),
                "msg": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": errors})

    application.state.settings = resolved_settings
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    application.include_router(health_router)
    application.include_router(metadata_router)
    application.include_router(prediction_router)
    return application


app = create_app()
