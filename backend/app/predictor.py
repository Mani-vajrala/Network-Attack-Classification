"""Preprocess validated raw flow records and produce model predictions."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from .model_loader import ModelBundle
from src.preprocessing import preprocess_inference_batch

logger = logging.getLogger(__name__)


class FeaturePayloadError(ValueError):
    """Raised when a flow does not match the saved raw input feature schema."""

    def __init__(
        self,
        missing_features: Sequence[str],
        extra_features: Sequence[str],
        invalid_features: Sequence[str] = (),
    ) -> None:
        self.missing_features = list(missing_features)
        self.extra_features = list(extra_features)
        self.invalid_features = list(invalid_features)
        super().__init__("Feature names do not match the required raw input schema")


class InferenceError(RuntimeError):
    """Raised when trusted preprocessing or model inference fails."""


@dataclass(frozen=True)
class Prediction:
    predicted_class: str
    predicted_class_id: int
    confidence: Optional[float]
    probabilities: Optional[Dict[str, float]]
    model_name: str


def predict_flows(
    bundle: ModelBundle, flows: Sequence[Mapping[str, float]]
) -> List[Prediction]:
    """Transform raw feature rows once, cast to float32, and predict in one batch."""
    rows: List[List[float]] = []
    expected_names = bundle.input_feature_names
    expected_set = set(expected_names)
    for features in flows:
        supplied_names = set(features)
        missing = [name for name in expected_names if name not in supplied_names]
        extra = sorted(supplied_names.difference(expected_set))
        if missing or extra:
            raise FeaturePayloadError(missing, extra)
        row = []
        invalid_features = []
        for name in expected_names:
            try:
                value = float(features[name])
            except (TypeError, ValueError, OverflowError):
                invalid_features.append(name)
                continue
            if not np.isfinite(value):
                invalid_features.append(name)
                continue
            row.append(value)
        if invalid_features:
            raise FeaturePayloadError([], [], invalid_features)
        rows.append(row)

    raw_frame = pd.DataFrame(rows, columns=expected_names, dtype=np.float64)
    try:
        transformed = preprocess_inference_batch(raw_frame, bundle.preprocessor)
        transformed_values = np.asarray(transformed, dtype=np.float64)
        if transformed_values.shape != (len(rows), len(bundle.model_feature_names)):
            raise ValueError("Preprocessor output shape does not match model metadata")
    except (ValueError, TypeError, RuntimeError, FloatingPointError, OverflowError) as exc:
        raise InferenceError("Preprocessing failed") from exc

    invalid_output = ~np.isfinite(transformed_values) | (
        np.abs(transformed_values) > np.finfo(np.float32).max
    )
    if invalid_output.any():
        invalid_names = [
            bundle.model_feature_names[index]
            for index in np.flatnonzero(invalid_output.any(axis=0))
        ]
        raise FeaturePayloadError([], [], invalid_names)

    model_matrix = np.asarray(transformed_values, dtype=np.float32, order="C")
    try:
        predictions = np.asarray(bundle.model.predict(model_matrix))
        probabilities = (
            np.asarray(bundle.model.predict_proba(model_matrix), dtype=np.float64)
            if bundle.supports_probabilities
            else None
        )
    except (ValueError, TypeError, RuntimeError, FloatingPointError, OverflowError) as exc:
        raise InferenceError("Model inference failed") from exc

    if len(predictions) != len(rows):
        raise InferenceError("Model returned an unexpected number of predictions")
    if probabilities is not None and probabilities.shape != (
        len(rows),
        len(bundle.class_names),
    ):
        raise InferenceError("Model returned probabilities with an unexpected shape")

    results: List[Prediction] = []
    for index, predicted_value in enumerate(predictions):
        predicted_class = str(predicted_value)
        if predicted_class not in bundle.label_mapping:
            raise InferenceError("Model predicted a class outside the saved label mapping")
        class_probabilities: Optional[Dict[str, float]] = None
        confidence: Optional[float] = None
        if probabilities is not None:
            values = probabilities[index]
            if not np.isfinite(values).all():
                raise InferenceError("Model returned non-finite class probabilities")
            class_probabilities = {
                class_name: float(values[class_index])
                for class_index, class_name in enumerate(bundle.class_names)
            }
            confidence = float(np.max(values))
        results.append(
            Prediction(
                predicted_class=predicted_class,
                predicted_class_id=bundle.label_mapping[predicted_class],
                confidence=confidence,
                probabilities=class_probabilities,
                model_name=bundle.model_name,
            )
        )
    return results
