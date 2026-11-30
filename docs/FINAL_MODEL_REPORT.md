# Final Model Report

## Selection

- Selected candidate: **Tuned Random Forest**
- Model type: `RandomForestClassifier`
- Parameters: `{'n_estimators': 40, 'min_samples_split': 20, 'min_samples_leaf': 5, 'max_features': 0.5, 'max_depth': 24, 'class_weight': 'balanced_subsample', 'n_jobs': 2, 'random_state': 42}`
- Training rows: **1,764,676**
- Training duration: **1083.449 seconds**
- Feature count: **74**
- Feature order and label mapping: `artifacts/final/model_metadata.json`
- Selection reason: Selected the candidate with the highest validation macro F1; exact ties are broken by lower validation prediction time, then smaller source artifact.

## Validation selection metrics

| Candidate | Training rows | Training time (s) | Prediction time (s) | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline Random Forest | 1,764,676 | 606.086 | 2.656 | 0.962856 | 0.689226 | 0.800429 | 0.661108 | 0.978027 |
| Tuned Random Forest | 1,764,676 | 1083.449 | 2.336 | 0.965225 | 0.667725 | 0.825966 | 0.670344 | 0.979294 |

## Untouched test evaluation

The final model was persisted before the test split was loaded. The test split was evaluated once after selection; no hyperparameters or model choices were changed using these results.

- Test rows: **378,145**
- Prediction time: **3.505 seconds**
- Accuracy: **0.964744**
- Macro precision: **0.647074**
- Macro recall: **0.885701**
- Macro F1: **0.666618**
- Weighted precision: **0.995540**
- Weighted recall: **0.964744**
- Weighted F1: **0.979031**

### Test per-class metrics

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.999446 | 0.958596 | 0.978595 | 314,368 |
| Bot | 0.036209 | 0.972696 | 0.069819 | 293 |
| DDoS | 0.998076 | 0.999531 | 0.998803 | 19,202 |
| DoS GoldenEye | 0.985852 | 0.993519 | 0.989671 | 1,543 |
| DoS Hulk | 0.985222 | 0.995870 | 0.990518 | 25,908 |
| DoS Slowhttptest | 0.949029 | 0.997449 | 0.972637 | 784 |
| DoS slowloris | 0.975699 | 0.995043 | 0.985276 | 807 |
| FTP-Patator | 0.992170 | 0.996629 | 0.994395 | 890 |
| Heartbleed | 0.333333 | 1.000000 | 0.500000 | 1 |
| Infiltration | 1.000000 | 0.666667 | 0.800000 | 6 |
| PortScan | 0.995000 | 0.999631 | 0.997310 | 13,538 |
| SSH-Patator | 0.265161 | 0.923395 | 0.412009 | 483 |
| Web Attack - Brute Force | 0.044216 | 0.660633 | 0.082884 | 221 |
| Web Attack - Sql Injection | 0.006079 | 0.666667 | 0.012048 | 3 |
| Web Attack - XSS | 0.140625 | 0.459184 | 0.215311 | 98 |

Confusion matrix: `../artifacts/final/test_confusion_matrix.csv`  
Complete metrics, class-wise results, and normalized confusion matrix: `../artifacts/final/selected_model_report.json`.

## Reproducibility and limitations

- Random seed: 42.
- Features were already transformed using the saved Phase 3 preprocessing artifact. No preprocessing was refit or applied to validation/test.
- All 15 original classes and their saved label mapping were retained.
- CICIDS2017 is a highly imbalanced, controlled-lab dataset; test performance is a held-out estimate, not a guarantee of production performance. Metrics for very rare classes have substantial sampling uncertainty.
