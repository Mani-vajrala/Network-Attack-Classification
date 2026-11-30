"""Select, persist, then evaluate the final model on the untouched test split."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd

from src.config import PROJECT_ROOT, RANDOM_STATE
from src.models.evaluate import evaluate_classifier, load_validation_data

EXPERIMENTS_DIR = PROJECT_ROOT / "artifacts" / "experiments"
PROCESSED_DATA_DIR = PROJECT_ROOT / "dataset" / "processed"
PROCESSED_ARTIFACTS_DIR = PROCESSED_DATA_DIR / "artifacts"
EVALUATION_DIR = PROJECT_ROOT / "artifacts" / "evaluation"
TUNING_DIR = EVALUATION_DIR / "tuning"
FINAL_DIR = PROJECT_ROOT / "artifacts" / "final"


def _metric_table(results: List[Dict[str, Any]]) -> str:
    columns = (
        ("Accuracy", "accuracy"),
        ("Macro precision", "macro_precision"),
        ("Macro recall", "macro_recall"),
        ("Macro F1", "macro_f1"),
        ("Weighted F1", "weighted_f1"),
    )
    lines = [
        "| Candidate | Training rows | Training time (s) | Prediction time (s) | "
        + " | ".join(title for title, _ in columns)
        + " |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        metrics = result["validation_metrics"]
        values = " | ".join(f"{metrics[key]:.6f}" for _, key in columns)
        lines.append(
            f"| {result['candidate']} | {result['training_rows']:,} | "
            f"{result['training_time_s']:.3f} | "
            f"{metrics['prediction_time_s']:.3f} | {values} |"
        )
    return "\n".join(lines)


def _write_phase7_reports(
    tuning_metadata: Dict[str, Any], report: Dict[str, Any]
) -> None:
    docs_dir = PROJECT_ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    persisted_metadata = json.loads(
        (FINAL_DIR / "model_metadata.json").read_text(encoding="utf-8")
    )
    comparisons = report["validation_comparison"]
    cv = tuning_metadata["tuning"]
    sample_count_lines = "\n".join(
        f"| {label} | {count:,} |"
        for label, count in cv["sample_class_counts"].items()
    )
    cv_candidate_lines = "\n".join(
        f"| {item['rank']} | {item['mean_macro_f1']:.6f} | "
        f"{item['std_macro_f1']:.6f} | `{item['params']}` |"
        for item in cv["candidate_results"]
    )
    tuning_report = f"""# Phase 7 — Hyperparameter Tuning Report

## Protocol and data

- Training split: **{tuning_metadata['training_rows']:,} rows**; {tuning_metadata['feature_count']} already-transformed features.
- Hyperparameter search used only the training split, using a fixed-seed stratified subset of **{cv['sample_size']:,} rows**.
- Class coverage: **{cv['class_coverage']} / 15**; 3-fold shuffled `StratifiedKFold`, seed {tuning_metadata['random_state']}.
- Search: {cv['search_iterations']} randomized candidates, scored by macro F1. The chosen configuration was refit on the complete training split.
- Validation was used only to compare the saved Phase 5 baseline with this CV-selected refit. Test data was not used for tuning or selection.
- Baseline validation metrics were recomputed from its saved artifact and matched the Phase 6 report (absolute difference <= 1e-12).

### Tuning subset class counts

| Class | Sample rows |
|---|---:|
{sample_count_lines}

### Randomized CV results

| Rank | Mean CV macro F1 | Std. dev. | Parameters |
|---:|---:|---:|---|
{cv_candidate_lines}

Best CV score: **{cv['best_cv_macro_f1']:.6f}**  
Selected parameters: `{cv['best_params']}`  
Full-training refit time: **{tuning_metadata['training_time_s']:.3f} seconds**.

## Validation comparison

| Candidate | Training rows | Training time (s) | Prediction time (s) | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(
    f"| {row['candidate']} | {row['training_rows']:,} | "
    f"{row['training_time_s']:.3f} | {row['validation_metrics']['prediction_time_s']:.3f} | "
    f"{row['validation_metrics']['accuracy']:.6f} | "
    f"{row['validation_metrics']['macro_precision']:.6f} | "
    f"{row['validation_metrics']['macro_recall']:.6f} | "
    f"{row['validation_metrics']['macro_f1']:.6f} | "
    f"{row['validation_metrics']['weighted_f1']:.6f} |"
    for row in comparisons
)}

Selected candidate: **{report['selected_candidate']}**.  
Selection: {report['selection_reason']}

## Limitations

- Search scores are based on a 50,000-row stratified sample rather than full-data cross-validation; rare classes were retained at least three times for three-fold CV.
- The final tuned estimator was fit on the full training split. This full fit can take substantially longer and use more memory than a sampled CV fit.
- Randomized search compares a limited set of six configurations and is not an exhaustive optimization.
- The untouched test results are reported separately in [the final model report](./FINAL_MODEL_REPORT.md); they did not influence model selection.

## Artifacts

- Tuning estimator: `{tuning_metadata['model_path']}`
- CV table: `{tuning_metadata['cv_results_path']}`
- Validation comparison table: `{report['validation_comparison_path']}`
- Final model: `{report['final_model_path']}`
- Detailed candidate metrics and final test results: `../artifacts/final/selected_model_report.json`
"""
    (docs_dir / "HYPERPARAMETER_TUNING_REPORT.md").write_text(
        tuning_report, encoding="utf-8"
    )

    test_metrics = report["test_evaluation"]
    per_class_lines = "\n".join(
        f"| {label} | {values['precision']:.6f} | {values['recall']:.6f} | "
        f"{values['f1_score']:.6f} | {values['support']:,} |"
        for label, values in test_metrics["per_class"].items()
    )
    selected = next(
        row for row in comparisons if row["candidate"] == report["selected_candidate"]
    )
    test_report = f"""# Final Model Report

## Selection

- Selected candidate: **{report['selected_candidate']}**
- Model type: `{selected['configuration'].get('model_type', 'RandomForestClassifier')}`
- Parameters: `{selected['configuration']}`
- Training rows: **{selected['training_rows']:,}**
- Training duration: **{selected['training_time_s']:.3f} seconds**
- Feature count: **{persisted_metadata['feature_count']}**
- Feature order and label mapping: `artifacts/final/model_metadata.json`
- Selection reason: {report['selection_reason']}

## Validation selection metrics

{_metric_table(comparisons)}

## Untouched test evaluation

The final model was persisted before the test split was loaded. The test split was evaluated once after selection; no hyperparameters or model choices were changed using these results.

- Test rows: **{test_metrics['test_rows']:,}**
- Prediction time: **{test_metrics['prediction_time_s']:.3f} seconds**
- Accuracy: **{test_metrics['accuracy']:.6f}**
- Macro precision: **{test_metrics['macro_precision']:.6f}**
- Macro recall: **{test_metrics['macro_recall']:.6f}**
- Macro F1: **{test_metrics['macro_f1']:.6f}**
- Weighted precision: **{test_metrics['weighted_precision']:.6f}**
- Weighted recall: **{test_metrics['weighted_recall']:.6f}**
- Weighted F1: **{test_metrics['weighted_f1']:.6f}**

### Test per-class metrics

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
{per_class_lines}

Confusion matrix: `../artifacts/final/test_confusion_matrix.csv`  
Complete metrics, class-wise results, and normalized confusion matrix: `../artifacts/final/selected_model_report.json`.

## Reproducibility and limitations

- Random seed: {RANDOM_STATE}.
- Features were already transformed using the saved Phase 3 preprocessing artifact. No preprocessing was refit or applied to validation/test.
- All 15 original classes and their saved label mapping were retained.
- CICIDS2017 is a highly imbalanced, controlled-lab dataset; test performance is a held-out estimate, not a guarantee of production performance. Metrics for very rare classes have substantial sampling uncertainty.
"""
    (docs_dir / "FINAL_MODEL_REPORT.md").write_text(
        test_report, encoding="utf-8"
    )


def _load_baseline_metadata(experiments_dir: Path) -> Dict[str, Any]:
    records = []
    for path in Path(experiments_dir).glob("*_metadata.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("name") == "Random Forest":
            records.append(record)
    if len(records) != 1:
        raise ValueError(
            f"Expected exactly one Random Forest baseline metadata file; found {len(records)}"
        )
    return records[0]


def _load_test_data(
    feature_names: List[str], class_names: List[str]
) -> Tuple[np.ndarray, np.ndarray]:
    """Read the test split only when called after final artifacts have been persisted."""
    X_path = PROCESSED_DATA_DIR / "X_test.parquet"
    y_path = PROCESSED_DATA_DIR / "y_test.parquet"
    encoder_path = PROCESSED_ARTIFACTS_DIR / "label_encoder.joblib"
    for path in (X_path, y_path, encoder_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required final test artifact is missing: {path}")
    X_frame = pd.read_parquet(X_path)
    y_frame = pd.read_parquet(y_path)
    if X_frame.columns.astype(str).tolist() != feature_names:
        raise ValueError("Test feature order differs from the selected model feature order")
    if not {"Label", "label_id"}.issubset(y_frame.columns):
        raise ValueError("y_test.parquet must contain Label and label_id")
    if y_frame[["Label", "label_id"]].isna().any().any():
        raise ValueError("Test labels contain null values")
    if len(X_frame) != len(y_frame):
        raise ValueError("Test feature and target row counts do not match")

    label_encoder = joblib.load(encoder_path)
    persisted_classes = [str(label) for label in label_encoder.classes_.tolist()]
    if persisted_classes != class_names:
        raise ValueError("Test label mapping differs from the selected model class mapping")
    y_test = y_frame["Label"].astype(str).to_numpy()
    if set(np.unique(y_test)) != set(class_names):
        raise ValueError("Test labels do not contain the full persisted class set")
    if not np.array_equal(
        label_encoder.transform(y_test), y_frame["label_id"].to_numpy()
    ):
        raise ValueError("Test label_id values do not match label_encoder.joblib")
    X_test = X_frame.to_numpy(dtype=np.float32, copy=False)
    if not np.isfinite(X_test).all():
        raise ValueError("Test features contain NaN or infinite values")
    return X_test, y_test


def run_finalization(
    tuning_dir: Path = TUNING_DIR,
    final_dir: Path = FINAL_DIR,
    experiments_dir: Path = EXPERIMENTS_DIR,
    evaluation_dir: Path = EVALUATION_DIR,
) -> Dict[str, Any]:
    """Compare baseline/tuned on validation, save winner, then evaluate it once on test."""
    tuning_dir = Path(tuning_dir)
    final_dir = Path(final_dir)
    evaluation_dir = Path(evaluation_dir)
    tuning_metadata_path = tuning_dir / "random_forest_tuning_metadata.json"
    if not tuning_metadata_path.is_file():
        raise FileNotFoundError(f"Tuning metadata not found: {tuning_metadata_path}")
    tuning_metadata = json.loads(tuning_metadata_path.read_text(encoding="utf-8"))
    tuned_path = Path(tuning_metadata["model_path"])
    baseline_metadata = _load_baseline_metadata(Path(experiments_dir))
    baseline_path = Path(baseline_metadata["model_path"])
    for path in (baseline_path, tuned_path):
        if not path.is_file():
            raise FileNotFoundError(f"Saved candidate model not found: {path}")

    validation = load_validation_data()
    baseline_model = joblib.load(baseline_path)
    tuned_model = joblib.load(tuned_path)
    phase6_results_path = evaluation_dir / "evaluation_results.json"
    if not phase6_results_path.is_file():
        raise FileNotFoundError(f"Phase 6 results not found: {phase6_results_path}")
    phase6_results = json.loads(phase6_results_path.read_text(encoding="utf-8"))
    phase6_baseline = next(
        (
            result["metrics"]
            for result in phase6_results["results"]
            if result["model"] == "Random Forest"
        ),
        None,
    )
    if phase6_baseline is None:
        raise ValueError("Phase 6 results do not contain the Random Forest baseline")
    candidates = [
        ("Baseline Random Forest", baseline_model, baseline_path, baseline_metadata),
        ("Tuned Random Forest", tuned_model, tuned_path, tuning_metadata),
    ]
    results: List[Dict[str, Any]] = []
    for name, model, model_path, metadata in candidates:
        if model.n_features_in_ != len(validation.feature_names):
            raise ValueError(f"{name} feature count does not match validation data")
        if set(model.classes_) != set(validation.class_names):
            raise ValueError(f"{name} class set does not match the label encoder")
        metrics = evaluate_classifier(
            model,
            validation.X_val,
            validation.y_val,
            validation.class_names,
        )
        if name == "Baseline Random Forest":
            baseline_metric_keys = (
                "accuracy",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "weighted_f1",
            )
            mismatches = {
                key: (metrics[key], phase6_baseline[key])
                for key in baseline_metric_keys
                if not np.isclose(metrics[key], phase6_baseline[key], rtol=0, atol=1e-12)
            }
            if mismatches:
                raise ValueError(
                    f"Saved baseline validation metrics differ from Phase 6: {mismatches}"
                )
        results.append(
            {
                "candidate": name,
                "model_path": str(model_path.resolve()),
                "configuration": metadata["configuration"],
                "training_rows": metadata["training_rows"],
                "training_time_s": metadata["training_time_s"],
                "model_size_bytes": model_path.stat().st_size,
                "validation_metrics": metrics,
            }
        )

    winner = min(
        results,
        key=lambda result: (
            -result["validation_metrics"]["macro_f1"],
            result["validation_metrics"]["prediction_time_s"],
            result["model_size_bytes"],
        ),
    )
    selected_record = next(
        record for record in candidates if record[0] == winner["candidate"]
    )
    selected_model = selected_record[1]
    selected_source_path = selected_record[2]
    selected_metrics = winner["validation_metrics"]
    comparison_path = tuning_dir / "validation_comparison.csv"
    pd.DataFrame(
        [
            {
                "candidate": result["candidate"],
                "training_rows": result["training_rows"],
                "training_time_s": result["training_time_s"],
                "prediction_time_s": result["validation_metrics"]["prediction_time_s"],
                **{
                    key: result["validation_metrics"][key]
                    for key in (
                        "accuracy",
                        "macro_precision",
                        "macro_recall",
                        "macro_f1",
                        "weighted_precision",
                        "weighted_recall",
                        "weighted_f1",
                    )
                },
            }
            for result in results
        ]
    ).to_csv(comparison_path, index=False)

    label_encoder = joblib.load(PROCESSED_ARTIFACTS_DIR / "label_encoder.joblib")
    label_mapping = {
        str(label): int(index)
        for index, label in enumerate(label_encoder.classes_.tolist())
    }
    final_dir.mkdir(parents=True, exist_ok=True)
    final_model_path = final_dir / "final_model.joblib"
    joblib.dump(selected_model, final_model_path)
    selection_reason = (
        "Selected the candidate with the highest validation macro F1; exact ties "
        "are broken by lower validation prediction time, then smaller source artifact."
    )
    model_metadata = {
        "model_type": "RandomForestClassifier",
        "selected_candidate": winner["candidate"],
        "parameters": selected_model.get_params(deep=False),
        "feature_count": len(validation.feature_names),
        "feature_order": validation.feature_names,
        "label_mapping": label_mapping,
        "training_sample_count": int(winner["training_rows"]),
        "training_time_s": float(winner["training_time_s"]),
        "validation_metrics": selected_metrics,
        "preprocessing_artifacts": {
            "preprocessor": str(
                (PROCESSED_ARTIFACTS_DIR / "preprocessor.joblib").resolve()
            ),
            "feature_metadata": str(
                (PROCESSED_ARTIFACTS_DIR / "feature_metadata.json").resolve()
            ),
            "label_encoder": str(
                (PROCESSED_ARTIFACTS_DIR / "label_encoder.joblib").resolve()
            ),
            "note": "Input split matrices are already transformed; no preprocessing is applied here.",
        },
        "random_seed": RANDOM_STATE,
        "selection_reason": selection_reason,
        "source_model_path": str(selected_source_path.resolve()),
        "final_model_path": str(final_model_path.resolve()),
    }
    model_metadata_path = final_dir / "model_metadata.json"
    model_metadata_path.write_text(
        json.dumps(model_metadata, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    report = {
        "selected_model": model_metadata,
        "validation_comparison": results,
        "selected_candidate": winner["candidate"],
        "selection_reason": selection_reason,
        "final_model_path": str(final_model_path.resolve()),
        "validation_comparison_path": str(comparison_path.resolve()),
        "test_evaluation": None,
    }
    report_path = final_dir / "selected_model_report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Test data is deliberately loaded only after the selected model and metadata exist.
    persisted_model = joblib.load(final_model_path)
    if persisted_model.n_features_in_ != len(validation.feature_names):
        raise ValueError("Persisted final model feature count is inconsistent")
    if set(persisted_model.classes_) != set(validation.class_names):
        raise ValueError("Persisted final model classes are inconsistent")
    X_test, y_test = _load_test_data(validation.feature_names, validation.class_names)
    test_metrics = evaluate_classifier(
        persisted_model,
        X_test,
        y_test,
        validation.class_names,
    )
    test_metrics["test_rows"] = int(len(y_test))
    report["test_evaluation"] = test_metrics
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_phase7_reports(tuning_metadata, report)

    matrix = pd.DataFrame(
        test_metrics["confusion_matrix"],
        index=validation.class_names,
        columns=validation.class_names,
    )
    matrix.index.name = "actual"
    matrix.to_csv(final_dir / "test_confusion_matrix.csv")
    return {
        "model_metadata": model_metadata,
        "validation_comparison": results,
        "selected_candidate": winner["candidate"],
        "test_metrics": test_metrics,
        "final_model_path": str(final_model_path.resolve()),
        "metadata_path": str(model_metadata_path.resolve()),
        "report_path": str(report_path.resolve()),
    }


if __name__ == "__main__":
    print(json.dumps(run_finalization(), indent=2, ensure_ascii=False))
