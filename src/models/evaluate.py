"""Reusable validation evaluation for saved CICIDS2017 classifiers."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from src.config import PROJECT_ROOT

PROCESSED_DATA_DIR = PROJECT_ROOT / "dataset" / "processed"
PROCESSED_ARTIFACTS_DIR = PROCESSED_DATA_DIR / "artifacts"
EXPERIMENTS_DIR = PROJECT_ROOT / "artifacts" / "experiments"
EVALUATION_DIR = PROJECT_ROOT / "artifacts" / "evaluation"
REPORT_PATH = PROJECT_ROOT / "docs" / "MODEL_EVALUATION_REPORT.md"

MODEL_NAMES = [
    "Logistic Regression",
    "Decision Tree",
    "Random Forest",
    "K-Nearest Neighbors",
    "Support Vector Machine (LinearSVC)",
]
EXPECTED_TRAINING_ROWS = {
    "Logistic Regression": 1_764_676,
    "Decision Tree": 1_764_676,
    "Random Forest": 1_764_676,
    "K-Nearest Neighbors": 20_000,
    "Support Vector Machine (LinearSVC)": 150_000,
}


@dataclass
class ValidationData:
    """Validation features and labels aligned to the persisted label mapping."""

    X_val: np.ndarray
    y_val: np.ndarray
    feature_names: List[str]
    class_names: List[str]
    class_counts: Dict[str, int]


def load_validation_data(
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifacts_dir: Path = PROCESSED_ARTIFACTS_DIR,
) -> ValidationData:
    """Load only the validation split and verify its saved feature/label schemas."""
    processed_dir = Path(processed_dir)
    artifacts_dir = Path(artifacts_dir)
    X_path = processed_dir / "X_val.parquet"
    y_path = processed_dir / "y_val.parquet"
    metadata_path = artifacts_dir / "feature_metadata.json"
    encoder_path = artifacts_dir / "label_encoder.joblib"
    for path in (X_path, y_path, metadata_path, encoder_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required validation artifact is missing: {path}")

    X_frame = pd.read_parquet(X_path)
    y_frame = pd.read_parquet(y_path)
    if not {"Label", "label_id"}.issubset(y_frame.columns):
        raise ValueError("y_val.parquet must contain Label and label_id")
    if y_frame[["Label", "label_id"]].isna().any().any():
        raise ValueError("Validation labels contain null values")
    if len(X_frame) != len(y_frame):
        raise ValueError(f"X_val has {len(X_frame)} rows but y_val has {len(y_frame)} rows")

    feature_names = X_frame.columns.astype(str).tolist()
    with metadata_path.open(encoding="utf-8") as file:
        feature_metadata = json.load(file)
    if feature_names != feature_metadata.get("output_feature_names"):
        raise ValueError("Validation feature columns do not match feature_metadata.json")

    label_encoder = joblib.load(encoder_path)
    class_names = [str(label) for label in label_encoder.classes_.tolist()]
    if class_names != feature_metadata.get("label_classes_ordered"):
        raise ValueError("Label encoder classes do not match feature_metadata.json")

    y_val = y_frame["Label"].astype(str).to_numpy()
    if set(np.unique(y_val)) != set(class_names):
        raise ValueError("Validation labels do not contain exactly all 15 encoded classes")
    encoded_labels = label_encoder.transform(y_val)
    if not np.array_equal(encoded_labels, y_frame["label_id"].to_numpy()):
        raise ValueError("y_val label_id values do not match label_encoder.joblib")

    X_val = X_frame.to_numpy(dtype=np.float32, copy=False)
    if not np.isfinite(X_val).all():
        raise ValueError("X_val contains NaN or infinite feature values")
    return ValidationData(
        X_val=X_val,
        y_val=y_val,
        feature_names=feature_names,
        class_names=class_names,
        class_counts={
            label: int((y_val == label).sum()) for label in class_names
        },
    )


def evaluate_classifier(
    estimator: Any,
    X_val: np.ndarray,
    y_val: Sequence[str],
    class_names: Sequence[str],
    batch_size: int = 8192,
    prediction_decoder: Optional[Callable[[np.ndarray], np.ndarray]] = None,
) -> Dict[str, Any]:
    """Evaluate every validation row, batching prediction and returning both confusion matrices."""
    if len(X_val) != len(y_val):
        raise ValueError(f"X_val has {len(X_val)} rows but y_val has {len(y_val)} labels")
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    if not class_names or len(set(class_names)) != len(class_names):
        raise ValueError("class_names must be a non-empty sequence of unique labels")
    if set(np.unique(y_val)) != set(class_names):
        raise ValueError("Validation labels must represent every class exactly by label set")

    predictions = []
    started_at = time.perf_counter()
    for start in range(0, len(X_val), batch_size):
        batch_predictions = np.asarray(
            estimator.predict(X_val[start : start + batch_size])
        )
        if prediction_decoder is not None:
            batch_predictions = np.asarray(prediction_decoder(batch_predictions))
        predictions.append(batch_predictions)
    prediction_time_s = time.perf_counter() - started_at

    y_pred = np.concatenate(predictions) if predictions else np.asarray([])
    if len(y_pred) != len(y_val):
        raise ValueError(f"Estimator predicted {len(y_pred)} rows for {len(y_val)} labels")
    unknown_predictions = set(np.unique(y_pred)).difference(class_names)
    if unknown_predictions:
        raise ValueError(f"Estimator predicted unknown classes: {sorted(unknown_predictions)}")

    labels = list(class_names)
    report = classification_report(
        y_val,
        y_pred,
        labels=labels,
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(y_val, y_pred, labels=labels)
    supports = matrix.sum(axis=1, keepdims=True)
    normalized_matrix = np.divide(
        matrix,
        supports,
        out=np.zeros(matrix.shape, dtype=np.float64),
        where=supports != 0,
    )
    per_class = {
        label: {
            "precision": float(report[label]["precision"]),
            "recall": float(report[label]["recall"]),
            "f1_score": float(report[label]["f1-score"]),
            "support": int(report[label]["support"]),
        }
        for label in labels
    }

    return {
        "accuracy": float(accuracy_score(y_val, y_pred)),
        "macro_precision": float(
            precision_score(y_val, y_pred, labels=labels, average="macro", zero_division=0)
        ),
        "macro_recall": float(
            recall_score(y_val, y_pred, labels=labels, average="macro", zero_division=0)
        ),
        "macro_f1": float(
            f1_score(y_val, y_pred, labels=labels, average="macro", zero_division=0)
        ),
        "weighted_precision": float(
            precision_score(
                y_val, y_pred, labels=labels, average="weighted", zero_division=0
            )
        ),
        "weighted_recall": float(
            recall_score(y_val, y_pred, labels=labels, average="weighted", zero_division=0)
        ),
        "weighted_f1": float(
            f1_score(y_val, y_pred, labels=labels, average="weighted", zero_division=0)
        ),
        "macro_average": {
            "precision": float(report["macro avg"]["precision"]),
            "recall": float(report["macro avg"]["recall"]),
            "f1_score": float(report["macro avg"]["f1-score"]),
            "support": int(report["macro avg"]["support"]),
        },
        "weighted_average": {
            "precision": float(report["weighted avg"]["precision"]),
            "recall": float(report["weighted avg"]["recall"]),
            "f1_score": float(report["weighted avg"]["f1-score"]),
            "support": int(report["weighted avg"]["support"]),
        },
        "per_class": per_class,
        "confusion_matrix": matrix.tolist(),
        "normalized_confusion_matrix": normalized_matrix.tolist(),
        "class_names": labels,
        "validation_rows": int(len(y_val)),
        "prediction_time_s": float(prediction_time_s),
        "predict_proba_supported": callable(getattr(estimator, "predict_proba", None)),
    }


def analyze_random_forest(
    metrics: Dict[str, Any],
    feature_importances: Optional[Sequence[float]] = None,
    feature_names: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Summarize Random Forest class outcomes, confusion pairs, and feature importance."""
    class_names = metrics["class_names"]
    matrix = np.asarray(metrics["confusion_matrix"], dtype=np.int64)
    per_class = metrics["per_class"]
    attack_classes = [label for label in class_names if label != "BENIGN"]

    class_errors = []
    for index, label in enumerate(class_names):
        support = int(matrix[index].sum())
        correct = int(matrix[index, index])
        class_errors.append(
            {
                "class": label,
                "support": support,
                "correct": correct,
                "misclassified": support - correct,
                "misclassification_rate": (
                    float((support - correct) / support) if support else 0.0
                ),
                "f1_score": float(per_class[label]["f1_score"]),
            }
        )

    confusion_pairs = []
    for actual_index, actual_label in enumerate(class_names):
        for predicted_index, predicted_label in enumerate(class_names):
            if actual_index == predicted_index:
                continue
            count = int(matrix[actual_index, predicted_index])
            if count:
                confusion_pairs.append(
                    {
                        "actual": actual_label,
                        "predicted": predicted_label,
                        "count": count,
                    }
                )
    confusion_pairs.sort(key=lambda row: (-row["count"], row["actual"], row["predicted"]))
    attack_classes_by_f1 = sorted(
        attack_classes,
        key=lambda label: (per_class[label]["f1_score"], label),
    )

    analysis: Dict[str, Any] = {
        "best_attack_classes_by_f1": [
            {"class": label, **per_class[label]}
            for label in reversed(attack_classes_by_f1[-5:])
        ],
        "weakest_attack_classes_by_f1": [
            {"class": label, **per_class[label]}
            for label in attack_classes_by_f1[:5]
        ],
        "most_misclassified_classes_by_count": sorted(
            class_errors,
            key=lambda row: (-row["misclassified"], row["class"]),
        )[:10],
        "highest_attack_misclassification_rates": sorted(
            [row for row in class_errors if row["class"] != "BENIGN"],
            key=lambda row: (-row["misclassification_rate"], row["class"]),
        )[:10],
        "most_common_confusion_pairs": confusion_pairs[:10],
        "feature_importance_supported": feature_importances is not None,
        "feature_importances": [],
    }
    if feature_importances is not None:
        importances = np.asarray(feature_importances, dtype=np.float64)
        if feature_names is None or len(importances) != len(feature_names):
            raise ValueError("Feature importance length must match the validation feature names")
        if not np.isfinite(importances).all():
            raise ValueError("Random Forest feature importances contain non-finite values")
        ranked = np.argsort(-importances, kind="stable")[:15]
        analysis["feature_importances"] = [
            {
                "feature": str(feature_names[index]),
                "importance": float(importances[index]),
            }
            for index in ranked
        ]
    return analysis


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, Path):
        return str(value)
    return value


def _load_model_metadata(experiments_dir: Path) -> Dict[str, Dict[str, Any]]:
    metadata_by_name: Dict[str, Dict[str, Any]] = {}
    for metadata_path in sorted(experiments_dir.glob("*_metadata.json")):
        with metadata_path.open(encoding="utf-8") as file:
            record = json.load(file)
        name = record.get("name")
        if not name:
            raise ValueError(f"Model metadata has no model name: {metadata_path}")
        if name in metadata_by_name:
            raise ValueError(f"Duplicate metadata records for model {name!r}")
        record["_metadata_path"] = str(metadata_path)
        metadata_by_name[name] = record
    return metadata_by_name


def _save_confusion_matrix(
    matrix: Sequence[Sequence[float]],
    class_names: Sequence[str],
    path: Path,
    normalized: bool = False,
) -> None:
    frame = pd.DataFrame(matrix, index=class_names, columns=class_names)
    frame.index.name = "actual"
    frame.to_csv(path, float_format="%.8f" if normalized else None)


def _build_comparison(results: Sequence[Dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for result in results:
        metrics = result.get("metrics") or {}
        rows.append(
            {
                "model": result["model"],
                "status": result["status"],
                "training_rows": result.get("training_rows"),
                "prediction_time_s": metrics.get("prediction_time_s"),
                "accuracy": metrics.get("accuracy"),
                "macro_precision": metrics.get("macro_precision"),
                "macro_recall": metrics.get("macro_recall"),
                "macro_f1": metrics.get("macro_f1"),
                "weighted_precision": metrics.get("weighted_precision"),
                "weighted_recall": metrics.get("weighted_recall"),
                "weighted_f1": metrics.get("weighted_f1"),
                "predict_proba_supported": metrics.get("predict_proba_supported"),
                "error": result.get("error"),
            }
        )
    return pd.DataFrame(rows)


def _plot_evaluation_results(
    results: Sequence[Dict[str, Any]],
    class_names: Sequence[str],
    evaluation_dir: Path,
) -> List[str]:
    import matplotlib.pyplot as plt
    import seaborn as sns

    sns.set_theme(style="whitegrid", context="notebook")
    evaluated = [result for result in results if result["status"] == "evaluated"]
    chart_paths: List[str] = []
    if evaluated:
        labels = [result["model"] for result in evaluated]
        accuracies = [result["metrics"]["accuracy"] for result in evaluated]
        macro_f1 = [result["metrics"]["macro_f1"] for result in evaluated]

        for metric, values, filename, title, color in (
            ("macro_f1", macro_f1, "model_comparison_macro_f1.png", "Validation Macro F1", "#2878B5"),
            ("accuracy", accuracies, "model_comparison_accuracy.png", "Validation Accuracy", "#55A868"),
        ):
            fig, ax = plt.subplots(figsize=(11, 6))
            bars = ax.bar(labels, values, color=color, edgecolor="#333333", linewidth=0.6)
            ax.set_ylim(0, 1)
            ax.set_ylabel("Score")
            ax.set_title(title)
            ax.tick_params(axis="x", labelrotation=25)
            for label in ax.get_xticklabels():
                label.set_horizontalalignment("right")
            for bar, value in zip(bars, values):
                ax.annotate(
                    f"{value:.3f}",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    fontsize=9,
                )
            fig.tight_layout()
            path = evaluation_dir / filename
            fig.savefig(path, dpi=180, bbox_inches="tight")
            plt.close(fig)
            chart_paths.append(str(path))

        f1_table = pd.DataFrame(
            {
                result["model"]: {
                    label: result["metrics"]["per_class"][label]["f1_score"]
                    for label in class_names
                }
                for result in evaluated
            }
        ).T
        fig, ax = plt.subplots(figsize=(16, max(4, 0.9 * len(evaluated))))
        sns.heatmap(
            f1_table,
            annot=True,
            fmt=".2f",
            vmin=0,
            vmax=1,
            cmap="RdYlGn",
            linewidths=0.3,
            ax=ax,
        )
        ax.set_title("Per-class validation F1 by model")
        ax.set_xlabel("Class")
        ax.set_ylabel("Model")
        ax.tick_params(axis="x", labelrotation=40)
        ax.tick_params(axis="y", labelrotation=0)
        fig.tight_layout()
        path = evaluation_dir / "per_class_f1_comparison.png"
        fig.savefig(path, dpi=180, bbox_inches="tight")
        plt.close(fig)
        chart_paths.append(str(path))

    forest = next(
        (
            result
            for result in results
            if result["model"] == "Random Forest" and result["status"] == "evaluated"
        ),
        None,
    )
    if forest is not None:
        metrics = forest["metrics"]
        for matrix_key, filename, title, normalized in (
            (
                "confusion_matrix",
                "random_forest_confusion_matrix.png",
                "Random Forest Confusion Matrix (counts)",
                False,
            ),
            (
                "normalized_confusion_matrix",
                "random_forest_normalized_confusion_matrix.png",
                "Random Forest Confusion Matrix (row-normalized)",
                True,
            ),
        ):
            fig, ax = plt.subplots(figsize=(15, 13))
            sns.heatmap(
                metrics[matrix_key],
                annot=normalized,
                fmt=".2f" if normalized else "g",
                cmap="Blues",
                xticklabels=class_names,
                yticklabels=class_names,
                cbar=True,
                ax=ax,
                annot_kws={"size": 7},
            )
            ax.set_title(title)
            ax.set_xlabel("Predicted class")
            ax.set_ylabel("Actual class")
            ax.tick_params(axis="x", labelrotation=45)
            ax.tick_params(axis="y", labelrotation=0)
            fig.tight_layout()
            path = evaluation_dir / filename
            fig.savefig(path, dpi=180, bbox_inches="tight")
            plt.close(fig)
            chart_paths.append(str(path))

        feature_importance = forest.get("random_forest_analysis", {}).get(
            "feature_importances", []
        )
        if feature_importance:
            importance_frame = pd.DataFrame(feature_importance).sort_values(
                "importance", ascending=True
            )
            fig, ax = plt.subplots(figsize=(12, 8))
            ax.barh(
                importance_frame["feature"],
                importance_frame["importance"],
                color="#4C72B0",
                edgecolor="#333333",
                linewidth=0.5,
            )
            ax.set_title("Random Forest - Top 15 Feature Importances")
            ax.set_xlabel("Mean decrease in impurity (normalized importance)")
            ax.set_ylabel("Feature")
            fig.tight_layout()
            path = evaluation_dir / "random_forest_top_15_feature_importance.png"
            fig.savefig(path, dpi=180, bbox_inches="tight")
            plt.close(fig)
            chart_paths.append(str(path))
    return chart_paths


def _render_report(
    results: Sequence[Dict[str, Any]],
    comparison: pd.DataFrame,
    evaluation_data: ValidationData,
    report_path: Path,
    chart_paths: Sequence[str],
) -> None:
    evaluated = [result for result in results if result["status"] == "evaluated"]
    best = max(evaluated, key=lambda row: row["metrics"]["macro_f1"]) if evaluated else None
    forest = next(
        (
            result
            for result in results
            if result["model"] == "Random Forest" and result["status"] == "evaluated"
        ),
        None,
    )
    lines = [
        "# Phase 6 - Detailed Model Evaluation",
        "",
        f"**Generated:** {datetime.now().astimezone().isoformat(timespec='seconds')}  ",
        "**Evaluation split:** validation only. No test split was loaded or evaluated.",
        "",
        "## Data and evaluation protocol",
        "",
        f"- Validation matrix: **{len(evaluation_data.y_val):,} rows x {len(evaluation_data.feature_names)} preprocessed `float32` features**.",
        f"- Target: **{len(evaluation_data.class_names)} original label classes**, mapped by the existing `label_encoder.joblib`.",
        "- Features were already transformed by the saved Phase 3 preprocessing pipeline. No refitting or additional transformation was performed.",
        "- Saved Phase 5 Joblib models and their adjacent `*_metadata.json` records were discovered and loaded from `artifacts/experiments/`.",
        "- Metrics use hard-label predictions over every validation row. Probability outputs are not required; LinearSVC does not expose `predict_proba()`.",
        "- Confusion matrix rows are actual classes and columns are predicted classes. The normalized matrix divides each row by its actual-class support.",
        "",
        "### Validation class supports",
        "",
        "| Class | Support |",
        "|---|---:|",
    ]
    for label in evaluation_data.class_names:
        lines.append(f"| {label} | {evaluation_data.class_counts[label]:,} |")

    lines.extend(
        [
            "",
            "## Model comparison",
            "",
            "KNN and LinearSVC used subsets during Phase 5; these measurements are not equivalent full-data training comparisons. The evaluation itself covers the full validation set for each successfully loaded model.",
            "",
            "| Model | Status | Training rows | Prediction time (s) | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted precision | Weighted recall | Weighted F1 | `predict_proba` |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for result in results:
        metrics = result.get("metrics") or {}
        count = result.get("training_rows")
        cells = [
            result["model"],
            result["status"],
            f"{count:,}" if count is not None else "n/a",
            f"{metrics['prediction_time_s']:.3f}" if metrics else "n/a",
            f"{metrics['accuracy']:.6f}" if metrics else "n/a",
            f"{metrics['macro_precision']:.6f}" if metrics else "n/a",
            f"{metrics['macro_recall']:.6f}" if metrics else "n/a",
            f"{metrics['macro_f1']:.6f}" if metrics else "n/a",
            f"{metrics['weighted_precision']:.6f}" if metrics else "n/a",
            f"{metrics['weighted_recall']:.6f}" if metrics else "n/a",
            f"{metrics['weighted_f1']:.6f}" if metrics else "n/a",
            str(metrics.get("predict_proba_supported", "n/a")) if metrics else "n/a",
        ]
        lines.append("| " + " | ".join(cells) + " |")
        if result.get("error"):
            lines.append(f"\nEvaluation error for **{result['model']}**: `{result['error']}`")

    if best:
        lines.extend(
            [
                "",
                f"**Best by validation macro F1:** {best['model']} "
                f"({best['metrics']['macro_f1']:.6f}).",
                "",
            ]
        )

    lines.extend(["### Per-class metrics", ""])
    for result in evaluated:
        lines.extend(
            [
                f"#### {result['model']}",
                "",
                "| Class | Precision | Recall | F1 | Support |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for label in evaluation_data.class_names:
            class_metric = result["metrics"]["per_class"][label]
            lines.append(
                f"| {label} | {class_metric['precision']:.6f} | "
                f"{class_metric['recall']:.6f} | {class_metric['f1_score']:.6f} | "
                f"{class_metric['support']:,} |"
            )
        lines.append("")

    if forest:
        analysis = forest.get("random_forest_analysis", {})
        lines.extend(
            [
                "## Random Forest deep analysis",
                "",
                "### Best and weakest attack classes by F1",
                "",
                "BENIGN is excluded from these attack-class rankings.",
                "",
                "| Rank | Class | Precision | Recall | F1 | Support |",
                "|---|---|---:|---:|---:|---:|",
            ]
        )
        for rank, item in enumerate(analysis["best_attack_classes_by_f1"], 1):
            lines.append(
                f"| Best {rank} | {item['class']} | {item['precision']:.6f} | "
                f"{item['recall']:.6f} | {item['f1_score']:.6f} | {item['support']:,} |"
            )
        for rank, item in enumerate(analysis["weakest_attack_classes_by_f1"], 1):
            lines.append(
                f"| Weakest {rank} | {item['class']} | {item['precision']:.6f} | "
                f"{item['recall']:.6f} | {item['f1_score']:.6f} | {item['support']:,} |"
            )

        lines.extend(
            [
                "",
                "### Frequently misclassified classes",
                "",
                "Counts show absolute validation errors; rates help distinguish high-volume BENIGN errors from smaller classes with larger relative error.",
                "",
                "| Actual class | Support | Misclassified | Error rate |",
                "|---|---:|---:|---:|",
            ]
        )
        for item in analysis["most_misclassified_classes_by_count"]:
            lines.append(
                f"| {item['class']} | {item['support']:,} | {item['misclassified']:,} | "
                f"{item['misclassification_rate']:.4f} |"
            )
        lines.extend(
            [
                "",
                "#### Highest attack-class error rates",
                "",
                "| Actual class | Support | Misclassified | Error rate |",
                "|---|---:|---:|---:|",
            ]
        )
        for item in analysis["highest_attack_misclassification_rates"]:
            lines.append(
                f"| {item['class']} | {item['support']:,} | {item['misclassified']:,} | "
                f"{item['misclassification_rate']:.4f} |"
            )
        lines.extend(
            [
                "",
                "### Most common off-diagonal confusion pairs",
                "",
                "| Actual | Predicted | Count |",
                "|---|---|---:|",
            ]
        )
        for pair in analysis["most_common_confusion_pairs"]:
            lines.append(f"| {pair['actual']} | {pair['predicted']} | {pair['count']:,} |")

        lines.extend(
            [
                "",
                "### Feature importance",
                "",
                "Random Forest exposes impurity-based `feature_importances_`; the top 15 are listed below. These scores describe split-based predictive contribution in this fitted forest and **do not establish causation**.",
                "",
                "| Rank | Feature | Importance |",
                "|---:|---|---:|",
            ]
        )
        for rank, item in enumerate(analysis.get("feature_importances", []), 1):
            lines.append(f"| {rank} | {item['feature']} | {item['importance']:.8f} |")

    lines.extend(
        [
            "",
            "## Training-sample and interpretation limitations",
            "",
            "- Logistic Regression, Decision Tree, and Random Forest were trained on 1,764,676 rows each.",
            "- KNN was trained on 20,000 rows; LinearSVC was trained on 150,000 rows. Their validation metrics use the full validation set, but training-size differences mean they are not direct full-data training comparisons.",
            "- LinearSVC is a linear one-vs-rest SVM and has no `predict_proba()` method. This workflow evaluates it using `predict()` and does not attempt probability-dependent metrics.",
            "- Logistic Regression's Phase 5 metadata records an lbfgs convergence warning at its 200-iteration limit; this evaluator does not refit or alter that model.",
            "- Heartbleed, Web Attack - Sql Injection, and Infiltration have validation supports of only 2, 3, and 5, respectively. Their class-level metrics are highly uncertain.",
            "- CICIDS2017 is a 2017 controlled-lab dataset with severe class imbalance; random validation performance is not a guarantee of performance on future or production traffic.",
            "",
            "## Generated outputs",
            "",
            "Metrics and matrices are saved under `artifacts/evaluation/`. Figures:",
            "",
        ]
    )
    for chart_path in chart_paths:
        lines.append(f"- `../artifacts/evaluation/{Path(chart_path).name}`")
    lines.extend(
        [
            "- `model_comparison.csv` and `model_comparison.json`",
            "- `per_class_metrics.csv`",
            "- `evaluation_results.json`",
            "- One raw and one row-normalized confusion-matrix CSV per successfully evaluated model",
            "",
        ]
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def run_detailed_evaluation(
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifacts_dir: Path = PROCESSED_ARTIFACTS_DIR,
    experiments_dir: Path = EXPERIMENTS_DIR,
    evaluation_dir: Path = EVALUATION_DIR,
    report_path: Path = REPORT_PATH,
    prediction_batch_size: int = 8192,
) -> Dict[str, Any]:
    """Load saved Phase 5 models, evaluate validation predictions, and save Phase 6 outputs."""
    validation_data = load_validation_data(processed_dir, artifacts_dir)
    experiments_dir = Path(experiments_dir)
    evaluation_dir = Path(evaluation_dir)
    evaluation_dir.mkdir(parents=True, exist_ok=True)
    saved_metadata = _load_model_metadata(experiments_dir)
    results: List[Dict[str, Any]] = []

    for model_name in MODEL_NAMES:
        metadata = saved_metadata.get(model_name)
        if metadata is None:
            results.append(
                {
                    "model": model_name,
                    "status": "failed",
                    "training_rows": EXPECTED_TRAINING_ROWS[model_name],
                    "error": f"No *_metadata.json record for {model_name!r} in {experiments_dir}",
                }
            )
            continue

        result: Dict[str, Any] = {
            "model": model_name,
            "status": "failed",
            "training_rows": metadata.get("training_rows"),
            "configuration": metadata.get("configuration"),
            "phase5_metadata_path": metadata.get("_metadata_path"),
            "phase5_model_path": metadata.get("model_path"),
            "error": None,
        }
        try:
            if metadata.get("status") != "evaluated":
                raise ValueError(
                    f"Saved Phase 5 status is {metadata.get('status')!r}, not 'evaluated'"
                )
            expected_rows = EXPECTED_TRAINING_ROWS[model_name]
            if metadata.get("training_rows") != expected_rows:
                raise ValueError(
                    f"Expected Phase 5 training_rows={expected_rows}, "
                    f"found {metadata.get('training_rows')!r}"
                )
            if metadata.get("class_names") != validation_data.class_names:
                raise ValueError("Saved model metadata class order differs from validation encoder")
            model_path = Path(metadata.get("model_path", ""))
            if not model_path.is_file():
                raise FileNotFoundError(f"Saved Joblib model not found: {model_path}")

            estimator = joblib.load(model_path)
            if hasattr(estimator, "n_features_in_") and (
                int(estimator.n_features_in_) != len(validation_data.feature_names)
            ):
                raise ValueError(
                    f"Model expects {estimator.n_features_in_} features; "
                    f"validation data has {len(validation_data.feature_names)}"
                )
            model_classes = getattr(estimator, "classes_", None)
            if model_classes is not None and set(map(str, model_classes)) != set(
                validation_data.class_names
            ):
                raise ValueError("Saved estimator does not contain all 15 expected classes")

            metrics = evaluate_classifier(
                estimator,
                validation_data.X_val,
                validation_data.y_val,
                validation_data.class_names,
                batch_size=prediction_batch_size,
            )
            result["metrics"] = metrics
            result["status"] = "evaluated"
            slug = model_path.stem
            _save_confusion_matrix(
                metrics["confusion_matrix"],
                validation_data.class_names,
                evaluation_dir / f"{slug}_confusion_matrix.csv",
            )
            _save_confusion_matrix(
                metrics["normalized_confusion_matrix"],
                validation_data.class_names,
                evaluation_dir / f"{slug}_normalized_confusion_matrix.csv",
                normalized=True,
            )

            if model_name == "Random Forest":
                importances = getattr(estimator, "feature_importances_", None)
                result["random_forest_analysis"] = analyze_random_forest(
                    metrics,
                    feature_importances=importances,
                    feature_names=validation_data.feature_names,
                )
                importance_rows = result["random_forest_analysis"]["feature_importances"]
                pd.DataFrame(importance_rows).to_csv(
                    evaluation_dir / "random_forest_top_15_feature_importance.csv",
                    index=False,
                )
                pd.DataFrame(
                    [
                        {
                            "feature": name,
                            "importance": float(value),
                        }
                        for name, value in zip(
                            validation_data.feature_names, importances
                        )
                    ]
                ).sort_values("importance", ascending=False).to_csv(
                    evaluation_dir / "random_forest_feature_importances_all.csv",
                    index=False,
                )
        except Exception as exc:
            result["status"] = "failed"
            result["error"] = f"{type(exc).__name__}: {exc}"
        results.append(result)

    comparison = _build_comparison(results)
    comparison.to_csv(evaluation_dir / "model_comparison.csv", index=False)
    per_class_rows = []
    for result in results:
        metrics = result.get("metrics")
        if not metrics:
            continue
        for label in validation_data.class_names:
            per_class_rows.append(
                {"model": result["model"], "class": label, **metrics["per_class"][label]}
            )
    pd.DataFrame(per_class_rows).to_csv(
        evaluation_dir / "per_class_metrics.csv", index=False
    )

    chart_paths = _plot_evaluation_results(
        results, validation_data.class_names, evaluation_dir
    )
    successful = [result for result in results if result["status"] == "evaluated"]
    best_model = (
        max(successful, key=lambda row: row["metrics"]["macro_f1"])["model"]
        if successful
        else None
    )
    payload = {
        "validation_rows": len(validation_data.y_val),
        "feature_count": len(validation_data.feature_names),
        "class_names": validation_data.class_names,
        "class_counts": validation_data.class_counts,
        "best_model_by_macro_f1": best_model,
        "results": results,
        "charts": chart_paths,
        "evaluation_directory": str(evaluation_dir),
        "report_path": str(report_path),
    }
    (evaluation_dir / "evaluation_results.json").write_text(
        json.dumps(_jsonable(payload), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _render_report(results, comparison, validation_data, Path(report_path), chart_paths)
    return payload
