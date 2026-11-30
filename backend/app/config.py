"""Environment-backed settings for the prediction service."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_PROJECT_ROOT = BACKEND_DIR.parent
project_root_string = str(DEFAULT_PROJECT_ROOT)
if project_root_string not in sys.path:
    sys.path.insert(0, project_root_string)
load_dotenv(BACKEND_DIR / ".env")


def _resolve_path(value: str, project_root: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


@dataclass(frozen=True)
class Settings:
    """Resolved paths and request limits used by one application instance."""

    project_root: Path
    model_path: Path
    model_metadata_path: Path
    feature_metadata_path: Path
    preprocessor_path: Path
    label_encoder_path: Path
    max_batch_size: int
    cors_origins: Tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        root_path = Path(
            os.getenv("PROJECT_ROOT", str(DEFAULT_PROJECT_ROOT))
        ).expanduser()
        if not root_path.is_absolute():
            root_path = BACKEND_DIR / root_path
        project_root = root_path.resolve()
        max_batch_value = os.getenv("MAX_BATCH_SIZE", "256")
        try:
            max_batch_size = int(max_batch_value)
        except ValueError as exc:
            raise ValueError("MAX_BATCH_SIZE must be a positive integer") from exc
        if max_batch_size < 1:
            raise ValueError("MAX_BATCH_SIZE must be a positive integer")

        origins_value = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:5173,"
            "http://127.0.0.1:3000,http://127.0.0.1:5173",
        )
        cors_origins = tuple(
            origin.strip() for origin in origins_value.split(",") if origin.strip()
        )
        return cls(
            project_root=project_root,
            model_path=_resolve_path(
                os.getenv("MODEL_PATH", "artifacts/final/final_model.joblib"),
                project_root,
            ),
            model_metadata_path=_resolve_path(
                os.getenv(
                    "MODEL_METADATA_PATH", "artifacts/final/model_metadata.json"
                ),
                project_root,
            ),
            feature_metadata_path=_resolve_path(
                os.getenv(
                    "FEATURE_METADATA_PATH",
                    "dataset/processed/artifacts/feature_metadata.json",
                ),
                project_root,
            ),
            preprocessor_path=_resolve_path(
                os.getenv(
                    "PREPROCESSOR_PATH",
                    "dataset/processed/artifacts/preprocessor.joblib",
                ),
                project_root,
            ),
            label_encoder_path=_resolve_path(
                os.getenv(
                    "LABEL_ENCODER_PATH",
                    "dataset/processed/artifacts/label_encoder.joblib",
                ),
                project_root,
            ),
            max_batch_size=max_batch_size,
            cors_origins=cors_origins,
        )
