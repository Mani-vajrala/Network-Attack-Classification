"""Training-only, resource-aware Random Forest hyperparameter search."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold

from src.config import PROJECT_ROOT, RANDOM_STATE

PROCESSED_DATA_DIR = PROJECT_ROOT / "dataset" / "processed"
PROCESSED_ARTIFACTS_DIR = PROCESSED_DATA_DIR / "artifacts"
TUNING_DIR = PROJECT_ROOT / "artifacts" / "evaluation" / "tuning"
TUNING_SAMPLE_SIZE = 50_000
CV_SPLITS = 3
SEARCH_ITERATIONS = 6
MODEL_JOBS = 2


def _load_training_split() -> Tuple[np.ndarray, np.ndarray, List[str], List[str]]:
    """Load and validate only the training split; validation/test files are untouched."""
    X_path = PROCESSED_DATA_DIR / "X_train.parquet"
    y_path = PROCESSED_DATA_DIR / "y_train.parquet"
    metadata_path = PROCESSED_ARTIFACTS_DIR / "feature_metadata.json"
    encoder_path = PROCESSED_ARTIFACTS_DIR / "label_encoder.joblib"
    for path in (X_path, y_path, metadata_path, encoder_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required training artifact is missing: {path}")

    X_frame = pd.read_parquet(X_path)
    y_frame = pd.read_parquet(y_path)
    if not {"Label", "label_id"}.issubset(y_frame.columns):
        raise ValueError("y_train.parquet must contain Label and label_id")
    if y_frame[["Label", "label_id"]].isna().any().any():
        raise ValueError("Training labels contain null values")
    if len(X_frame) != len(y_frame):
        raise ValueError("Training feature and target row counts do not match")
    forbidden = {"Label", "label", "label_id", "target", "Target"}
    if forbidden.intersection(X_frame.columns):
        raise ValueError("Target-like columns are present in X_train.parquet")

    with metadata_path.open(encoding="utf-8") as file:
        feature_metadata = json.load(file)
    feature_names = X_frame.columns.astype(str).tolist()
    if feature_names != feature_metadata.get("output_feature_names"):
        raise ValueError("Training features do not match feature_metadata.json")

    label_encoder = joblib.load(encoder_path)
    class_names = [str(label) for label in label_encoder.classes_.tolist()]
    if class_names != feature_metadata.get("label_classes_ordered"):
        raise ValueError("Label encoder classes do not match feature_metadata.json")
    y_train = y_frame["Label"].astype(str).to_numpy()
    if set(np.unique(y_train)) != set(class_names):
        raise ValueError("Training labels do not contain the full persisted class set")
    if not np.array_equal(
        label_encoder.transform(y_train), y_frame["label_id"].to_numpy()
    ):
        raise ValueError("Training label_id values do not match label_encoder.joblib")

    X_train = X_frame.to_numpy(dtype=np.float32, copy=False)
    if not np.isfinite(X_train).all():
        raise ValueError("Training features contain NaN or infinite values")
    return X_train, y_train, feature_names, class_names


def _stratified_sample_indices(
    y: np.ndarray,
    sample_size: int,
    minimum_per_class: int,
    random_state: int,
) -> np.ndarray:
    """Allocate a reproducible stratified sample while retaining CV support per class."""
    classes, class_ids, class_counts = np.unique(
        y, return_inverse=True, return_counts=True
    )
    if np.any(class_counts < minimum_per_class):
        rare = {
            str(classes[index]): int(class_counts[index])
            for index in np.flatnonzero(class_counts < minimum_per_class)
        }
        raise ValueError(
            f"Cannot retain at least {minimum_per_class} rows per CV class: {rare}"
        )
    reserved = np.full(len(classes), minimum_per_class, dtype=np.int64)
    if sample_size < int(reserved.sum()):
        raise ValueError("Tuning sample is too small to retain every class for CV")
    if sample_size >= len(y):
        return np.arange(len(y))

    remaining = sample_size - int(reserved.sum())
    capacities = class_counts - reserved
    ideal = remaining * capacities / capacities.sum()
    allocations = reserved + np.floor(ideal).astype(np.int64)
    remainder = sample_size - int(allocations.sum())
    if remainder:
        fractional = ideal - np.floor(ideal)
        order = np.lexsort((np.arange(len(classes)), -fractional))
        for class_index in order:
            if remainder == 0:
                break
            if allocations[class_index] < class_counts[class_index]:
                allocations[class_index] += 1
                remainder -= 1

    rng = np.random.default_rng(random_state)
    selected_parts = []
    for class_index, count in enumerate(allocations):
        indices = np.flatnonzero(class_ids == class_index)
        selected_parts.append(
            rng.choice(indices, size=int(count), replace=False)
        )
    selected = np.concatenate(selected_parts)
    rng.shuffle(selected)
    sampled_counts = np.bincount(class_ids[selected], minlength=len(classes))
    if (
        len(selected) != sample_size
        or np.any(sampled_counts < minimum_per_class)
        or set(np.unique(y[selected])) != set(classes)
    ):
        raise ValueError("Stratified tuning sample failed size/class coverage checks")
    return selected


def run_tuning(
    sample_size: int = TUNING_SAMPLE_SIZE,
    cv_splits: int = CV_SPLITS,
    n_iter: int = SEARCH_ITERATIONS,
    random_state: int = RANDOM_STATE,
    output_dir: Path = TUNING_DIR,
) -> Dict[str, Any]:
    """Search on a train-only stratified sample, then refit CV-best params on full train."""
    if cv_splits < 2:
        raise ValueError("cv_splits must be at least 2")
    if n_iter < 1:
        raise ValueError("n_iter must be positive")

    X_train, y_train, feature_names, class_names = _load_training_split()
    sample_indices = _stratified_sample_indices(
        y_train, sample_size, cv_splits, random_state
    )
    X_sample = X_train[sample_indices]
    y_sample = y_train[sample_indices]
    sample_counts = {
        label: int((y_sample == label).sum()) for label in class_names
    }

    estimator = RandomForestClassifier(
        n_jobs=MODEL_JOBS,
        random_state=random_state,
    )
    parameter_distributions = {
        "n_estimators": [40, 60, 80],
        "max_depth": [16, 20, 24],
        "min_samples_split": [10, 20],
        "min_samples_leaf": [5, 10, 20],
        "max_features": ["sqrt", 0.5],
        "class_weight": [None, "balanced_subsample"],
    }
    cv = StratifiedKFold(
        n_splits=cv_splits, shuffle=True, random_state=random_state
    )
    search = RandomizedSearchCV(
        estimator=estimator,
        param_distributions=parameter_distributions,
        n_iter=n_iter,
        scoring="f1_macro",
        cv=cv,
        refit=False,
        n_jobs=1,
        random_state=random_state,
        error_score="raise",
        return_train_score=False,
        verbose=1,
    )
    search.fit(X_sample, y_sample)

    tuned_model = RandomForestClassifier(
        **search.best_params_,
        n_jobs=MODEL_JOBS,
        random_state=random_state,
    )
    fit_started = time.perf_counter()
    tuned_model.fit(X_train, y_train)
    full_training_time_s = time.perf_counter() - fit_started

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "random_forest_tuned.joblib"
    joblib.dump(tuned_model, model_path)

    cv_results = pd.DataFrame(search.cv_results_)
    cv_results_path = output_dir / "random_forest_cv_results.csv"
    cv_results.to_csv(cv_results_path, index=False)
    cv_summary = [
        {
            "rank": int(row["rank_test_score"]),
            "mean_macro_f1": float(row["mean_test_score"]),
            "std_macro_f1": float(row["std_test_score"]),
            "params": row["params"],
        }
        for row in cv_results.sort_values("rank_test_score").to_dict("records")
    ]
    metadata = {
        "model_type": "RandomForestClassifier",
        "configuration": {
            **search.best_params_,
            "n_jobs": MODEL_JOBS,
            "random_state": random_state,
        },
        "training_rows": int(len(y_train)),
        "training_time_s": float(full_training_time_s),
        "feature_count": len(feature_names),
        "feature_names": feature_names,
        "class_names": class_names,
        "random_state": random_state,
        "tuning": {
            "data_split": "training only",
            "sample_size": int(len(y_sample)),
            "sample_class_counts": sample_counts,
            "class_coverage": len(sample_counts),
            "cv_splits": cv_splits,
            "cv_type": "StratifiedKFold(shuffle=True)",
            "search_iterations": n_iter,
            "scoring": "f1_macro",
            "best_cv_macro_f1": float(search.best_score_),
            "best_params": search.best_params_,
            "candidate_results": cv_summary,
            "limitations": (
                "Search used a reproducible stratified subset; the selected parameters "
                "were subsequently refit on the complete training split."
            ),
        },
        "model_path": str(model_path.resolve()),
        "cv_results_path": str(cv_results_path.resolve()),
        "sklearn_version": sklearn.__version__,
    }
    metadata_path = output_dir / "random_forest_tuning_metadata.json"
    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    result = run_tuning()
    print(json.dumps(result, indent=2, ensure_ascii=False))
