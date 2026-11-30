"""Load and validate trusted local model artifacts at application startup."""

from __future__ import annotations

import json
import logging
import pickle
import struct
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib

from .config import Settings

logger = logging.getLogger(__name__)


class ModelArtifactError(RuntimeError):
    """Raised when a configured model bundle is missing or inconsistent."""


@dataclass(frozen=True)
class ModelBundle:
    model: Any
    preprocessor: Any
    label_encoder: Any
    model_metadata: Dict[str, Any]
    model_name: str
    model_version: Optional[str]
    input_feature_names: List[str]
    model_feature_names: List[str]
    class_names: List[str]
    label_mapping: Dict[str, int]
    supports_probabilities: bool


def _read_json(path: Path, artifact_name: str) -> Dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as file:
            value = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelArtifactError(
            f"Configured {artifact_name} metadata is unavailable or invalid"
        ) from exc
    if not isinstance(value, dict):
        raise ModelArtifactError(f"Configured {artifact_name} metadata must be an object")
    return value


def _load_joblib(path: Path, artifact_name: str) -> Any:
    try:
        return joblib.load(path)
    except (
        OSError,
        EOFError,
        ValueError,
        TypeError,
        ImportError,
        AttributeError,
        IndexError,
        KeyError,
        OverflowError,
        pickle.UnpicklingError,
        struct.error,
        zipfile.BadZipFile,
        zlib.error,
    ) as exc:
        raise ModelArtifactError(
            f"Configured {artifact_name} artifact could not be loaded"
        ) from exc


def load_model_bundle(settings: Settings) -> ModelBundle:
    """Load the selected estimator, fitted preprocessor, encoder and metadata."""
    required_paths = {
        "final model": settings.model_path,
        "model metadata": settings.model_metadata_path,
        "feature metadata": settings.feature_metadata_path,
        "preprocessor": settings.preprocessor_path,
        "label encoder": settings.label_encoder_path,
    }
    missing = [name for name, path in required_paths.items() if not path.is_file()]
    if missing:
        raise ModelArtifactError(
            "Required model artifacts are missing: " + ", ".join(missing)
        )

    model_metadata = _read_json(settings.model_metadata_path, "model")
    feature_metadata = _read_json(settings.feature_metadata_path, "feature")
    model = _load_joblib(settings.model_path, "final model")
    preprocessor = _load_joblib(settings.preprocessor_path, "preprocessor")
    label_encoder = _load_joblib(settings.label_encoder_path, "label encoder")

    try:
        input_feature_names = list(
            preprocessor.named_steps["sanitizer"].feature_names
        )
        model_feature_names = [
            str(name) for name in preprocessor.get_feature_names_out().tolist()
        ]
        class_names = [str(name) for name in label_encoder.classes_.tolist()]
        encoded_ids = label_encoder.transform(class_names)
    except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as exc:
        raise ModelArtifactError(
            "Preprocessor or label encoder does not expose the expected fitted schema"
        ) from exc

    if not input_feature_names or len(set(input_feature_names)) != len(input_feature_names):
        raise ModelArtifactError("Raw preprocessor input feature schema is invalid")
    if model_feature_names != feature_metadata.get("output_feature_names"):
        raise ModelArtifactError(
            "Preprocessor output features differ from feature_metadata.json"
        )
    if model_feature_names != model_metadata.get("feature_order"):
        raise ModelArtifactError(
            "Preprocessor output feature order differs from final model metadata"
        )
    if class_names != feature_metadata.get("label_classes_ordered"):
        raise ModelArtifactError(
            "Label encoder classes differ from feature metadata"
        )

    label_mapping = {
        name: int(class_id) for name, class_id in zip(class_names, encoded_ids)
    }
    if label_mapping != model_metadata.get("label_mapping"):
        raise ModelArtifactError(
            "Label encoder mapping differs from final model metadata"
        )
    model_classes = [str(name) for name in getattr(model, "classes_", [])]
    if model_classes != class_names:
        raise ModelArtifactError(
            "Final model classes/order differ from the persisted label encoder"
        )
    if getattr(model, "n_features_in_", None) != len(model_feature_names):
        raise ModelArtifactError(
            "Final model feature count differs from the preprocessor output schema"
        )
    if model_metadata.get("feature_count") != len(model_feature_names):
        raise ModelArtifactError(
            "Final model feature count differs from model metadata"
        )
    if not callable(getattr(preprocessor, "transform", None)):
        raise ModelArtifactError("Saved preprocessor does not support transform()")

    model_name = str(
        model_metadata.get("selected_candidate")
        or model_metadata.get("model_type")
        or "Random Forest"
    )
    version_value = model_metadata.get("model_version") or model_metadata.get("version")
    model_version = str(version_value) if version_value is not None else None
    return ModelBundle(
        model=model,
        preprocessor=preprocessor,
        label_encoder=label_encoder,
        model_metadata=model_metadata,
        model_name=model_name,
        model_version=model_version,
        input_feature_names=input_feature_names,
        model_feature_names=model_feature_names,
        class_names=class_names,
        label_mapping=label_mapping,
        supports_probabilities=callable(getattr(model, "predict_proba", None)),
    )
