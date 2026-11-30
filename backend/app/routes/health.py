"""Service health endpoint."""

from fastapi import APIRouter, Request

from ..schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    bundle = request.app.state.model_bundle
    if bundle is None:
        return HealthResponse(
            status="degraded",
            model_loading_status="unavailable",
            model_name="Random Forest",
            model_version=None,
        )
    return HealthResponse(
        status="ok",
        model_loading_status="loaded",
        model_name=bundle.model_name,
        model_version=bundle.model_version,
    )
