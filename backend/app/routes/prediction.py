"""Single-flow and batch prediction endpoints."""

import logging
from typing import Dict, List, Mapping

from fastapi import APIRouter, HTTPException, Request, status

from ..model_loader import ModelBundle
from ..predictor import (
    FeaturePayloadError,
    InferenceError,
    Prediction,
    predict_flows,
)
from ..schemas import (
    BatchPredictionRequest,
    BatchPredictionResponse,
    PredictionRequest,
    PredictionResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["prediction"])


def _require_bundle(request: Request) -> ModelBundle:
    bundle = request.app.state.model_bundle
    if bundle is None:
        raise HTTPException(status_code=503, detail="Model is unavailable")
    return bundle


def _predict(
    request: Request, features: List[Mapping[str, float]]
) -> List[Prediction]:
    bundle = _require_bundle(request)
    try:
        return predict_flows(bundle, features)
    except FeaturePayloadError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "features must match the raw input schema and contain "
                    "finite, representable numeric values"
                ),
                "missing_features": exc.missing_features,
                "extra_features": exc.extra_features,
                "invalid_numeric_features": exc.invalid_features,
            },
        ) from exc
    except InferenceError as exc:
        logger.exception("Prediction failed")
        raise HTTPException(
            status_code=503, detail="Prediction service is temporarily unavailable"
        ) from exc


def _response(prediction: Prediction) -> PredictionResponse:
    return PredictionResponse(
        predicted_class=prediction.predicted_class,
        predicted_class_id=prediction.predicted_class_id,
        confidence=prediction.confidence,
        probabilities=prediction.probabilities,
        model_name=prediction.model_name,
    )


@router.post("/predict", response_model=PredictionResponse)
def predict(
    payload: PredictionRequest, request: Request
) -> PredictionResponse:
    return _response(_predict(request, [payload.features])[0])


@router.post(
    "/predict/batch",
    response_model=BatchPredictionResponse,
    status_code=status.HTTP_200_OK,
)
def predict_batch(
    payload: BatchPredictionRequest, request: Request
) -> BatchPredictionResponse:
    settings = request.app.state.settings
    if len(payload.flows) > settings.max_batch_size:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Batch contains {len(payload.flows)} flows; "
                f"maximum allowed is {settings.max_batch_size}"
            ),
        )
    predictions = _predict(
        request, [flow.features for flow in payload.flows]
    )
    return BatchPredictionResponse(
        predictions=[_response(result) for result in predictions],
        count=len(predictions),
    )
