"""Validated, reproducible Phase 5 model training on existing processed splits."""

from __future__ import annotations

import json
import re
import time
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from src.config import PROJECT_ROOT, RANDOM_STATE
from src.models.evaluate import evaluate_classifier

PROCESSED_DATA_DIR = PROJECT_ROOT / "dataset" / "processed"
PROCESSED_ARTIFACTS_DIR = PROCESSED_DATA_DIR / "artifacts"
EXPERIMENTS_DIR = PROJECT_ROOT / "artifacts" / "experiments"
KNN_SAMPLE_SIZE = 20_000
SVM_SAMPLE_SIZE = 150_000
MODEL_JOBS = 2


@dataclass
class TrainingData:
    """Aligned training/validation matrices and verified label metadata."""

    X_train: np.ndarray
    X_val: np.ndarray
    y_train: np.ndarray
    y_val: np.ndarray
    feature_names: List[str]
    class_names: List[str]
    train_class_counts: Dict[str, int]
    val_class_counts: Dict[str, int]


@dataclass
class ModelRun:
    """Status, artifacts, and measured validation results for one classifier."""

    name: str
    status: str
    config: Dict[str, Any]
    notes: str
    training_rows: Optional[int]
    training_time_s: Optional[float] = None
    prediction_time_s: Optional[float] = None
    metrics: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    model_path: Optional[str] = None
    metadata_path: Optional[str] = None


@dataclass
class _ModelSpec:
    name: str
    estimator: Optional[Any]
    config: Dict[str, Any]
    notes: str
    sample_size: Optional[int] = None
    encoded_target: bool = False
    missing_dependency: Optional[str] = None


def _read_split(
    processed_dir: Path, split_name: str
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    X_path = processed_dir / f"X_{split_name}.parquet"
    y_path = processed_dir / f"y_{split_name}.parquet"
    if not X_path.is_file() or not y_path.is_file():
        raise FileNotFoundError(f"Required {split_name} split is missing: {X_path} or {y_path}")
    return pd.read_parquet(X_path), pd.read_parquet(y_path)


def load_training_data(
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifacts_dir: Path = PROCESSED_ARTIFACTS_DIR,
) -> TrainingData:
    """Load only train/validation Parquet splits and reject inconsistent artifacts."""
    processed_dir = Path(processed_dir)
    artifacts_dir = Path(artifacts_dir)
    X_train_df, y_train_df = _read_split(processed_dir, "train")
    X_val_df, y_val_df = _read_split(processed_dir, "val")

    required_target_columns = {"Label", "label_id"}
    for split_name, y_frame in (("train", y_train_df), ("validation", y_val_df)):
        missing = required_target_columns.difference(y_frame.columns)
        if missing:
            raise ValueError(f"{split_name} labels are missing columns: {sorted(missing)}")
        if y_frame[list(required_target_columns)].isna().any().any():
            raise ValueError(f"{split_name} labels contain null values")

    if X_train_df.columns.tolist() != X_val_df.columns.tolist():
        raise ValueError("Training and validation feature columns/order do not match")
    if len(X_train_df) != len(y_train_df) or len(X_val_df) != len(y_val_df):
        raise ValueError("Feature and target row counts do not match")
    forbidden_columns = {"Label", "label", "label_id", "target", "Target"}
    present_forbidden = forbidden_columns.intersection(X_train_df.columns)
    if present_forbidden:
        raise ValueError(f"Target-like columns found in model features: {sorted(present_forbidden)}")

    feature_names = X_train_df.columns.astype(str).tolist()
    feature_metadata_path = artifacts_dir / "feature_metadata.json"
    if not feature_metadata_path.is_file():
        raise FileNotFoundError(f"Feature metadata not found: {feature_metadata_path}")
    with feature_metadata_path.open(encoding="utf-8") as file:
        feature_metadata = json.load(file)
    expected_features = feature_metadata.get("output_feature_names")
    if expected_features is not None and feature_names != expected_features:
        raise ValueError("Parquet feature columns do not match feature_metadata.json")

    encoder_path = artifacts_dir / "label_encoder.joblib"
    if not encoder_path.is_file():
        raise FileNotFoundError(f"Label encoder not found: {encoder_path}")
    label_encoder = joblib.load(encoder_path)
    class_names = [str(label) for label in label_encoder.classes_.tolist()]
    metadata_classes = feature_metadata.get("label_classes_ordered")
    if metadata_classes is not None and class_names != metadata_classes:
        raise ValueError("Label encoder classes do not match feature_metadata.json")

    y_train = y_train_df["Label"].astype(str).to_numpy()
    y_val = y_val_df["Label"].astype(str).to_numpy()
    expected_classes = set(class_names)
    if set(np.unique(y_train)) != expected_classes:
        raise ValueError("Training labels do not contain exactly the encoder's full class set")
    if set(np.unique(y_val)) != expected_classes:
        raise ValueError("Validation labels do not contain exactly the encoder's full class set")
    encoded_train = label_encoder.transform(y_train)
    encoded_val = label_encoder.transform(y_val)
    if not np.array_equal(encoded_train, y_train_df["label_id"].to_numpy()):
        raise ValueError("Training label_id values do not match label_encoder.joblib")
    if not np.array_equal(encoded_val, y_val_df["label_id"].to_numpy()):
        raise ValueError("Validation label_id values do not match label_encoder.joblib")

    X_train = X_train_df.to_numpy(dtype=np.float32, copy=False)
    X_val = X_val_df.to_numpy(dtype=np.float32, copy=False)
    if not np.isfinite(X_train).all() or not np.isfinite(X_val).all():
        raise ValueError("Training or validation features contain NaN/Inf values")

    return TrainingData(
        X_train=X_train,
        X_val=X_val,
        y_train=y_train,
        y_val=y_val,
        feature_names=feature_names,
        class_names=class_names,
        train_class_counts={
            str(label): int(count) for label, count in pd.Series(y_train).value_counts().items()
        },
        val_class_counts={
            str(label): int(count) for label, count in pd.Series(y_val).value_counts().items()
        },
    )


def _stratified_indices(
    y: np.ndarray, sample_size: int, random_state: int
) -> np.ndarray:
    classes, class_ids, class_counts = np.unique(
        y, return_inverse=True, return_counts=True
    )
    if sample_size < len(classes):
        raise ValueError("Sample size must leave at least one row for every class")
    if sample_size >= len(y):
        return np.arange(len(y))

    allocations = np.ones(len(classes), dtype=np.int64)
    remaining = sample_size - len(classes)
    capacities = class_counts - allocations
    ideal = remaining * capacities / capacities.sum()
    extra = np.floor(ideal).astype(np.int64)
    allocations += extra
    unallocated = sample_size - int(allocations.sum())
    if unallocated:
        fractional = ideal - extra
        order = np.lexsort((np.arange(len(classes)), -fractional))
        for class_index in order:
            if unallocated == 0:
                break
            if allocations[class_index] < class_counts[class_index]:
                allocations[class_index] += 1
                unallocated -= 1

    rng = np.random.default_rng(random_state)
    selected_parts = []
    for class_index, count in enumerate(allocations):
        class_indices = np.flatnonzero(class_ids == class_index)
        selected_parts.append(
            rng.choice(class_indices, size=int(count), replace=False)
        )
    selected = np.concatenate(selected_parts)
    rng.shuffle(selected)
    if len(selected) != sample_size or set(np.unique(y[selected])) != set(classes):
        raise ValueError("Stratified sampling failed to preserve the requested size and classes")
    return selected


def _model_specs(
    class_names: Sequence[str],
    knn_sample_size: int,
    svm_sample_size: int,
) -> List[_ModelSpec]:
    specs = [
        _ModelSpec(
            name="Logistic Regression",
            estimator=LogisticRegression(
                solver="lbfgs",
                max_iter=200,
                tol=1e-3,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            ),
            config={
                "solver": "lbfgs",
                "max_iter": 200,
                "tol": 1e-3,
                "class_weight": "balanced",
                "random_state": RANDOM_STATE,
            },
            notes="Multinomial-capable lbfgs solver; train-derived balanced class weights.",
        ),
        _ModelSpec(
            name="Decision Tree",
            estimator=DecisionTreeClassifier(
                criterion="gini",
                max_depth=24,
                min_samples_leaf=5,
                min_samples_split=10,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            ),
            config={
                "criterion": "gini",
                "max_depth": 24,
                "min_samples_leaf": 5,
                "min_samples_split": 10,
                "class_weight": "balanced",
                "random_state": RANDOM_STATE,
            },
            notes="Depth and leaf-size limits bound tree size; balanced class weights.",
        ),
        _ModelSpec(
            name="Random Forest",
            estimator=RandomForestClassifier(
                n_estimators=60,
                criterion="gini",
                max_depth=24,
                max_features="sqrt",
                min_samples_leaf=5,
                min_samples_split=10,
                class_weight="balanced_subsample",
                n_jobs=MODEL_JOBS,
                random_state=RANDOM_STATE,
            ),
            config={
                "n_estimators": 60,
                "criterion": "gini",
                "max_depth": 24,
                "max_features": "sqrt",
                "min_samples_leaf": 5,
                "min_samples_split": 10,
                "class_weight": "balanced_subsample",
                "n_jobs": MODEL_JOBS,
                "random_state": RANDOM_STATE,
            },
            notes="Depth/leaf limits constrain memory; trees parallelized across two workers.",
        ),
        _ModelSpec(
            name="K-Nearest Neighbors",
            estimator=KNeighborsClassifier(
                n_neighbors=7,
                weights="distance",
                algorithm="brute",
                metric="euclidean",
                n_jobs=MODEL_JOBS,
            ),
            config={
                "n_neighbors": 7,
                "weights": "distance",
                "algorithm": "brute",
                "metric": "euclidean",
                "n_jobs": MODEL_JOBS,
                "sample_size": knn_sample_size,
            },
            notes=(
                "Deterministic stratified training subset; full validation predictions are "
                "batched. KNN stores the subset and has high validation-time distance cost."
            ),
            sample_size=knn_sample_size,
        ),
    ]

    try:
        from xgboost import XGBClassifier
    except ImportError as exc:
        specs.append(
            _ModelSpec(
                name="XGBoost",
                estimator=None,
                config={
                    "objective": "multi:softprob",
                    "num_class": len(class_names),
                    "tree_method": "hist",
                    "n_estimators": 150,
                    "max_depth": 8,
                    "learning_rate": 0.1,
                    "n_jobs": MODEL_JOBS,
                },
                notes="Not trained because the optional xgboost package is unavailable.",
                missing_dependency=f"xgboost is not installed ({exc}). Install with: pip install xgboost",
            )
        )
    else:
        specs.append(
            _ModelSpec(
                name="XGBoost",
                estimator=XGBClassifier(
                    objective="multi:softprob",
                    num_class=len(class_names),
                    eval_metric="mlogloss",
                    tree_method="hist",
                    n_estimators=150,
                    max_depth=8,
                    learning_rate=0.1,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    max_bin=128,
                    n_jobs=MODEL_JOBS,
                    random_state=RANDOM_STATE,
                ),
                config={
                    "objective": "multi:softprob",
                    "num_class": len(class_names),
                    "eval_metric": "mlogloss",
                    "tree_method": "hist",
                    "n_estimators": 150,
                    "max_depth": 8,
                    "learning_rate": 0.1,
                    "subsample": 0.8,
                    "colsample_bytree": 0.8,
                    "max_bin": 128,
                    "n_jobs": MODEL_JOBS,
                    "random_state": RANDOM_STATE,
                },
                notes="Histogram-based multiclass boosting with train-only class sample weights.",
                encoded_target=True,
            )
        )

    specs.append(
        _ModelSpec(
            name="Support Vector Machine (LinearSVC)",
            estimator=LinearSVC(
                C=0.1,
                class_weight="balanced",
                dual="auto",
                max_iter=1500,
                tol=1e-3,
                random_state=RANDOM_STATE,
            ),
            config={
                "implementation": "LinearSVC (linear kernel, one-vs-rest)",
                "C": 0.1,
                "class_weight": "balanced",
                "dual": "auto",
                "max_iter": 1500,
                "tol": 1e-3,
                "random_state": RANDOM_STATE,
                "sample_size": svm_sample_size,
            },
            notes=(
                "Kernel SVM is impractical at this scale. LinearSVC is trained on a "
                "reproducible stratified subset; it does not provide probabilities."
            ),
            sample_size=svm_sample_size,
        )
    )
    return specs


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    return value


def run_training(
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifacts_dir: Path = PROCESSED_ARTIFACTS_DIR,
    experiments_dir: Path = EXPERIMENTS_DIR,
    knn_sample_size: int = KNN_SAMPLE_SIZE,
    svm_sample_size: int = SVM_SAMPLE_SIZE,
    prediction_batch_size: int = 8192,
    model_names: Optional[Sequence[str]] = None,
) -> List[ModelRun]:
    """Train available models and evaluate them on all validation rows (never test)."""
    data = load_training_data(processed_dir, artifacts_dir)
    experiments_dir = Path(experiments_dir)
    experiments_dir.mkdir(parents=True, exist_ok=True)
    specs = _model_specs(data.class_names, knn_sample_size, svm_sample_size)
    if model_names is not None:
        requested_names = set(model_names)
        available_names = {spec.name for spec in specs}
        unknown_names = requested_names.difference(available_names)
        if unknown_names:
            raise ValueError(f"Unknown model names: {sorted(unknown_names)}")
        if not requested_names:
            raise ValueError("model_names must contain at least one model")
        specs = [spec for spec in specs if spec.name in requested_names]
    runs: List[ModelRun] = []

    for spec in specs:
        sample_size = min(spec.sample_size or len(data.y_train), len(data.y_train))
        run = ModelRun(
            name=spec.name,
            status="pending",
            config=spec.config,
            notes=spec.notes,
            training_rows=sample_size if spec.estimator is not None else None,
        )
        stem = _slugify(spec.name)
        model_path = experiments_dir / f"{stem}.joblib"
        metadata_path = experiments_dir / f"{stem}_metadata.json"
        run.metadata_path = str(metadata_path)

        if spec.estimator is None:
            run.status = "skipped"
            run.error = spec.missing_dependency
        else:
            try:
                if sample_size < len(data.y_train):
                    indices = _stratified_indices(data.y_train, sample_size, RANDOM_STATE)
                    X_fit = data.X_train[indices]
                    y_fit = data.y_train[indices]
                else:
                    X_fit = data.X_train
                    y_fit = data.y_train
                fit_target: np.ndarray = (
                    np.asarray(
                        # LabelEncoder uses the persisted order from preprocessing.
                        joblib.load(Path(artifacts_dir) / "label_encoder.joblib").transform(y_fit),
                        dtype=np.int32,
                    )
                    if spec.encoded_target
                    else y_fit
                )
                sample_weights = None
                if spec.encoded_target:
                    counts = pd.Series(y_fit).value_counts()
                    per_label_weight = {
                        label: len(y_fit) / (len(data.class_names) * int(counts[label]))
                        for label in data.class_names
                    }
                    sample_weights = np.asarray(
                        [per_label_weight[label] for label in y_fit], dtype=np.float32
                    )

                with warnings.catch_warnings(record=True) as caught_warnings:
                    warnings.simplefilter("always")
                    started_at = time.perf_counter()
                    if sample_weights is None:
                        spec.estimator.fit(X_fit, fit_target)
                    else:
                        spec.estimator.fit(
                            X_fit, fit_target, sample_weight=sample_weights
                        )
                    run.training_time_s = time.perf_counter() - started_at
                run.status = "trained"
                if caught_warnings:
                    run.notes += " Training warnings: " + " | ".join(
                        str(item.message) for item in caught_warnings
                    )

                decoder = None
                if spec.encoded_target:
                    label_encoder = joblib.load(Path(artifacts_dir) / "label_encoder.joblib")
                    decoder = lambda values: label_encoder.inverse_transform(
                        np.asarray(values, dtype=np.int64)
                    )
                run.metrics = evaluate_classifier(
                    spec.estimator,
                    data.X_val,
                    data.y_val,
                    data.class_names,
                    batch_size=prediction_batch_size,
                    prediction_decoder=decoder,
                )
                run.prediction_time_s = run.metrics["prediction_time_s"]
                run.status = "evaluated"
                run.model_path = str(model_path)
                joblib.dump(spec.estimator, model_path, compress=3)
                spec.estimator = None

                confusion_frame = pd.DataFrame(
                    run.metrics["confusion_matrix"],
                    index=data.class_names,
                    columns=data.class_names,
                )
                confusion_frame.index.name = "actual"
                confusion_frame.to_csv(experiments_dir / f"{stem}_confusion_matrix.csv")
            except Exception as exc:
                run.status = "failed"
                run.error = f"{type(exc).__name__}: {exc}"
                spec.estimator = None

        metadata = {
            "name": run.name,
            "status": run.status,
            "configuration": _jsonable(run.config),
            "notes": run.notes,
            "training_rows": run.training_rows,
            "training_time_s": run.training_time_s,
            "prediction_time_s": run.prediction_time_s,
            "validation_metrics": _jsonable(run.metrics),
            "error": run.error,
            "model_path": run.model_path,
            "feature_count": len(data.feature_names),
            "class_names": data.class_names,
            "random_state": RANDOM_STATE,
            "sklearn_version": sklearn.__version__,
        }
        metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        runs.append(run)

    summary = [
        {
            "model": run.name,
            "status": run.status,
            "training_rows": run.training_rows,
            "training_time_s": run.training_time_s,
            "prediction_time_s": run.prediction_time_s,
            "accuracy": run.metrics.get("accuracy") if run.metrics else None,
            "macro_precision": run.metrics.get("macro_precision") if run.metrics else None,
            "macro_recall": run.metrics.get("macro_recall") if run.metrics else None,
            "macro_f1": run.metrics.get("macro_f1") if run.metrics else None,
            "weighted_precision": run.metrics.get("weighted_precision") if run.metrics else None,
            "weighted_recall": run.metrics.get("weighted_recall") if run.metrics else None,
            "weighted_f1": run.metrics.get("weighted_f1") if run.metrics else None,
            "error": run.error,
        }
        for run in runs
    ]
    comparison_path = experiments_dir / "model_comparison.json"
    previous_summary = (
        json.loads(comparison_path.read_text(encoding="utf-8"))
        if comparison_path.is_file()
        else []
    )
    merged_summary = {row["model"]: row for row in previous_summary}
    merged_summary.update({row["model"]: row for row in summary})
    comparison_rows = list(merged_summary.values())
    comparison_path.write_text(
        json.dumps(comparison_rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pd.DataFrame(comparison_rows).to_csv(
        experiments_dir / "model_comparison.csv", index=False
    )
    return runs
