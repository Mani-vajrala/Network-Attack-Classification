# Phase 7 — Hyperparameter Tuning Report

## Protocol and data

- Training split: **1,764,676 rows**; 74 already-transformed features.
- Hyperparameter search used only the training split, using a fixed-seed stratified subset of **50,000 rows**.
- Class coverage: **15 / 15**; 3-fold shuffled `StratifiedKFold`, seed 42.
- Search: 6 randomized candidates, scored by macro F1. The chosen configuration was refit on the complete training split.
- Validation was used only to compare the saved Phase 5 baseline with this CV-selected refit. Test data was not used for tuning or selection.
- Baseline validation metrics were recomputed from its saved artifact and matched the Phase 6 report (absolute difference <= 1e-12).

### Tuning subset class counts

| Class | Sample rows |
|---|---:|
| BENIGN | 41,534 |
| Bot | 42 |
| DDoS | 2,540 |
| DoS GoldenEye | 207 |
| DoS Hulk | 3,425 |
| DoS Slowhttptest | 106 |
| DoS slowloris | 110 |
| FTP-Patator | 120 |
| Heartbleed | 3 |
| Infiltration | 4 |
| PortScan | 1,791 |
| SSH-Patator | 67 |
| Web Attack - Brute Force | 32 |
| Web Attack - Sql Injection | 3 |
| Web Attack - XSS | 16 |

### Randomized CV results

| Rank | Mean CV macro F1 | Std. dev. | Parameters |
|---:|---:|---:|---|
| 1 | 0.702057 | 0.054089 | `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 5, 'max_features': 0.5, 'max_depth': 24, 'class_weight': 'balanced_subsample'}` |
| 2 | 0.679200 | 0.020572 | `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 5, 'max_features': 'sqrt', 'max_depth': 16, 'class_weight': 'balanced_subsample'}` |
| 3 | 0.629498 | 0.041064 | `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 20, 'max_features': 0.5, 'max_depth': 24, 'class_weight': 'balanced_subsample'}` |
| 4 | 0.623609 | 0.034167 | `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 20, 'max_features': 0.5, 'max_depth': 20, 'class_weight': 'balanced_subsample'}` |
| 5 | 0.619337 | 0.031548 | `{'n_estimators': 40, 'min_samples_split': 10, 'min_samples_leaf': 20, 'max_features': 0.5, 'max_depth': 16, 'class_weight': 'balanced_subsample'}` |
| 6 | 0.552150 | 0.003725 | `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 20, 'max_features': 'sqrt', 'max_depth': 16, 'class_weight': None}` |

Best CV score: **0.702057**  
Selected parameters: `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 5, 'max_features': 0.5, 'max_depth': 24, 'class_weight': 'balanced_subsample'}`  
Full-training refit time: **1083.449 seconds**.

## Validation comparison

| Candidate | Training rows | Training time (s) | Prediction time (s) | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline Random Forest | 1,764,676 | 606.086 | 2.656 | 0.962856 | 0.689226 | 0.800429 | 0.661108 | 0.978027 |
| Tuned Random Forest | 1,764,676 | 1083.449 | 2.336 | 0.965225 | 0.667725 | 0.825966 | 0.670344 | 0.979294 |

Selected candidate: **Tuned Random Forest**.  
Selection: Selected the candidate with the highest validation macro F1; exact ties are broken by lower validation prediction time, then smaller source artifact.

## Limitations

- Search scores are based on a 50,000-row stratified sample rather than full-data cross-validation; rare classes were retained at least three times for three-fold CV.
- The final tuned estimator was fit on the full training split. This full fit can take substantially longer and use more memory than a sampled CV fit.
- Randomized search compares a limited set of six configurations and is not an exhaustive optimization.
- The untouched test results are reported separately in [the final model report](./FINAL_MODEL_REPORT.md); they did not influence model selection.

## Artifacts

- Tuning estimator: `../artifacts/evaluation/tuning/random_forest_tuned.joblib`
- CV table: `../artifacts/evaluation/tuning/random_forest_cv_results.csv`
- Validation comparison table: `../artifacts/evaluation/tuning/validation_comparison.csv`
- Final model: `../artifacts/final/final_model.joblib`
- Detailed candidate metrics and final test results: `../artifacts/final/selected_model_report.json`
