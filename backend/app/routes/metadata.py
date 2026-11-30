"""Persisted model and input schema metadata endpoint."""

from fastapi import APIRouter, HTTPException, Request

from ..model_loader import ModelBundle
from ..schemas import MetadataResponse

router = APIRouter(prefix="/api/v1", tags=["metadata"])


def _require_bundle(request: Request) -> ModelBundle:
    bundle = request.app.state.model_bundle
    if bundle is None:
        raise HTTPException(status_code=503, detail="Model is unavailable")
    return bundle


@router.get("/metadata", response_model=MetadataResponse)
def metadata(request: Request) -> MetadataResponse:
    bundle = _require_bundle(request)
    return MetadataResponse(
        model_name=bundle.model_name,
        model_version=bundle.model_version,
        expected_feature_count=len(bundle.model_feature_names),
        expected_feature_names=bundle.model_feature_names,
        model_input_dtype="float32",
        request_feature_count=len(bundle.input_feature_names),
        request_feature_names=bundle.input_feature_names,
        request_value_type="finite numeric",
        supported_attack_classes=bundle.class_names,
        label_mapping=bundle.label_mapping,
        prediction_probabilities_supported=bundle.supports_probabilities,
        preprocessing_applied_by_api=True,
    )
