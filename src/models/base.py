"""Base experiment class: wraps a sklearn-compatible estimator with timing, metrics and serialization."""

from __future__ import annotations

import json
import time
import warnings
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    cohen_kappa_score,
    f1_score,
    precision_score,
    recall_score,
)

EXPERIMENTS_DIR = Path(__file__).resolve().parent.parent.parent / "artifacts" / "experiments"
EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)


class BaseExperiment:
    """
    Wraps any sklearn-compatible multiclass estimator.

    Parameters
    ----------
    name : str
        Human-readable model name used for saving artifacts.
    estimator : sklearn estimator
        An unfitted sklearn-compatible classifier.
    params : dict
        Hyperparameter dict (for logging purposes; estimator should already be configured).
    notes : str
        Any free-form notes about design choices (memory constraints, sampling, etc.)
    """

    def __init__(
        self,
        name: str,
        estimator: Any,
        params: Dict[str, Any],
        notes: str = "",
    ) -> None:
        self.name = name
        self.estimator = estimator
        self.params = params
        self.notes = notes

        self.train_time_s: Optional[float] = None
        self.predict_time_val_s: Optional[float] = None
        self.val_metrics: Optional[Dict[str, Any]] = None
        self.error: Optional[str] = None
        self.fitted: bool = False

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    def fit(self, X_train: np.ndarray, y_train: np.ndarray) -> "BaseExperiment":
        """Fit the estimator on training data and record wall-clock training time."""
        try:
            t0 = time.perf_counter()
            self.estimator.fit(X_train, y_train)
            self.train_time_s = round(time.perf_counter() - t0, 3)
            self.fitted = True
        except Exception as exc:
            self.error = f"Training failed: {exc}"
            self.fitted = False
        return self

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------
    def evaluate(
        self,
        X_val: np.ndarray,
        y_val: np.ndarray,
        label_names: Optional[list] = None,
    ) -> Dict[str, Any]:
        """
        Run prediction on validation data, record prediction time, compute metrics.

        Returns the metrics dict (also stored as self.val_metrics).
        """
        if not self.fitted:
            self.val_metrics = {"error": self.error or "Model not fitted"}
            return self.val_metrics

        try:
            t0 = time.perf_counter()
            y_pred = self.estimator.predict(X_val)
            self.predict_time_val_s = round(time.perf_counter() - t0, 3)

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                report = classification_report(
                    y_val,
                    y_pred,
                    target_names=label_names,
                    output_dict=True,
                    zero_division=0,
                )

            self.val_metrics = {
                "accuracy": round(float(accuracy_score(y_val, y_pred)), 6),
                "balanced_accuracy": round(float(balanced_accuracy_score(y_val, y_pred)), 6),
                "macro_f1": round(float(f1_score(y_val, y_pred, average="macro", zero_division=0)), 6),
                "weighted_f1": round(float(f1_score(y_val, y_pred, average="weighted", zero_division=0)), 6),
                "macro_precision": round(float(precision_score(y_val, y_pred, average="macro", zero_division=0)), 6),
                "macro_recall": round(float(recall_score(y_val, y_pred, average="macro", zero_division=0)), 6),
                "cohen_kappa": round(float(cohen_kappa_score(y_val, y_pred)), 6),
                "per_class_report": report,
            }
        except Exception as exc:
            self.val_metrics = {"error": f"Evaluation failed: {exc}"}

        return self.val_metrics

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def save(self, directory: Optional[Path] = None) -> Path:
        """Save the fitted estimator and experiment metadata to disk."""
        save_dir = Path(directory) if directory else EXPERIMENTS_DIR
        save_dir.mkdir(parents=True, exist_ok=True)

        safe_name = self.name.lower().replace(" ", "_").replace("-", "_")

        model_path = save_dir / f"{safe_name}.joblib"
        meta_path = save_dir / f"{safe_name}_meta.json"

        if self.fitted:
            joblib.dump(self.estimator, model_path, compress=3)

        meta = {
            "name": self.name,
            "params": {k: str(v) for k, v in self.params.items()},
            "notes": self.notes,
            "fitted": self.fitted,
            "train_time_s": self.train_time_s,
            "predict_time_val_s": self.predict_time_val_s,
            "val_metrics": self.val_metrics,
            "error": self.error,
            "model_path": str(model_path) if self.fitted else None,
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=2, default=str)

        return model_path

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    def summary(self) -> str:
        """Return a compact one-line summary string."""
        status = "✓ fitted" if self.fitted else f"✗ failed: {self.error}"
        if self.val_metrics and "accuracy" in self.val_metrics:
            m = self.val_metrics
            return (
                f"{self.name:35s} | {status:12s} | "
                f"train={self.train_time_s:7.1f}s | "
                f"val_pred={self.predict_time_val_s:6.1f}s | "
                f"acc={m['accuracy']:.4f} | "
                f"macro_f1={m['macro_f1']:.4f} | "
                f"bal_acc={m['balanced_accuracy']:.4f}"
            )
        return f"{self.name:35s} | {status}"
