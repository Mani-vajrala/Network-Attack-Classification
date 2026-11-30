# Phase 5 - Model Training Report

**Generated:** 2026-11-29T22:52:13+05:30  
**Project:** Network Intrusion Detection and Attack Classification  
**Validation only:** the held-out test split was not loaded or used for fitting or model selection.

## Dataset and data verification

| Property | Value |
|---|---:|
| Training rows | 1,764,676 |
| Validation rows | 378,145 |
| Processed input features | 74 |
| Target classes | 15 |
| Feature dtype | `float32` |
| Feature preparation | Existing train-fitted Phase 3 pipeline; log1p/RobustScaler, binary flags and missingness indicators |
| Target representation | `Label` strings plus `label_id`, checked against saved `label_encoder.joblib` |

The training module loaded only `X_train.parquet`, `y_train.parquet`, `X_val.parquet`, and `y_val.parquet`. It verified matching feature column order, no target columns in `X`, finite values, matching label IDs, and presence of every encoder class in both splits. No test split was passed to any training or validation function.

### Class distributions

| Class | Train | Validation |
|---|---:|---:|
| BENIGN | 1,467,050 | 314,368 |
| Bot | 1,367 | 293 |
| DDoS | 89,609 | 19,202 |
| DoS GoldenEye | 7,200 | 1,543 |
| DoS Hulk | 120,903 | 25,908 |
| DoS Slowhttptest | 3,660 | 784 |
| DoS slowloris | 3,769 | 808 |
| FTP-Patator | 4,153 | 890 |
| Heartbleed | 8 | 2 |
| Infiltration | 25 | 5 |
| PortScan | 63,179 | 13,538 |
| SSH-Patator | 2,253 | 483 |
| Web Attack - Brute Force | 1,029 | 220 |
| Web Attack - Sql Injection | 15 | 3 |
| Web Attack - XSS | 456 | 98 |

## Algorithms, configurations, and measured validation results

Training time measures estimator `fit` only; KNN/SVM subset selection is excluded. Prediction time covers the complete validation split and is measured in batches. No hyperparameter search was performed.

| Model | Status | Training rows | Fit (s) | Predict full validation (s) | Accuracy | Macro P | Macro R | Macro F1 | Weighted P | Weighted R | Weighted F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | evaluated | 1,764,676 | 606.086 | 5.351 | 0.962856 | 0.689226 | 0.800429 | 0.661108 | 0.995564 | 0.962856 | 0.978027 |
| K-Nearest Neighbors | evaluated | 20,000 | 0.036 | 26.498 | 0.993537 | 0.689128 | 0.645509 | 0.658291 | 0.993349 | 0.993537 | 0.993342 |
| Decision Tree | evaluated | 1,764,676 | 181.187 | 0.200 | 0.954073 | 0.612963 | 0.823094 | 0.636504 | 0.994560 | 0.954073 | 0.972822 |
| Support Vector Machine (LinearSVC) | evaluated | 150,000 | 41.845 | 0.330 | 0.978733 | 0.512062 | 0.675977 | 0.559123 | 0.985289 | 0.978733 | 0.981449 |
| Logistic Regression | evaluated | 1,764,676 | 344.749 | 0.290 | 0.830364 | 0.337102 | 0.859929 | 0.392448 | 0.967976 | 0.830364 | 0.886867 |
| XGBoost | skipped | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |

### Model configurations and run notes

#### Logistic Regression

- **Status:** evaluated
- **Configuration:** `{"class_weight": "balanced", "max_iter": 200, "random_state": 42, "solver": "lbfgs", "tol": 0.001}`
- **Notes:** Multinomial-capable lbfgs solver; train-derived balanced class weights. Training warning: lbfgs failed to converge after the configured 200 iterations (status=1; total iteration limit reached).

#### Decision Tree

- **Status:** evaluated
- **Configuration:** `{"class_weight": "balanced", "criterion": "gini", "max_depth": 24, "min_samples_leaf": 5, "min_samples_split": 10, "random_state": 42}`
- **Notes:** Depth and leaf-size limits bound tree size; balanced class weights.

#### Random Forest

- **Status:** evaluated
- **Configuration:** `{"class_weight": "balanced_subsample", "criterion": "gini", "max_depth": 24, "max_features": "sqrt", "min_samples_leaf": 5, "min_samples_split": 10, "n_estimators": 60, "n_jobs": 2, "random_state": 42}`
- **Notes:** Depth/leaf limits constrain memory; trees parallelized across two workers.

#### K-Nearest Neighbors

- **Status:** evaluated
- **Configuration:** `{"algorithm": "brute", "metric": "euclidean", "n_jobs": 2, "n_neighbors": 7, "sample_size": 20000, "weights": "distance"}`
- **Notes:** Deterministic stratified training subset; full validation predictions are batched. KNN stores the subset and has high validation-time distance cost.

#### XGBoost

- **Status:** skipped
- **Configuration:** `{"learning_rate": 0.1, "max_depth": 8, "n_estimators": 150, "n_jobs": 2, "num_class": 15, "objective": "multi:softprob", "tree_method": "hist"}`
- **Notes:** Not trained because the optional xgboost package is unavailable.
- **Reason:** xgboost is not installed (No module named 'xgboost'). Install with: pip install xgboost

#### Support Vector Machine (LinearSVC)

- **Status:** evaluated
- **Configuration:** `{"C": 0.1, "class_weight": "balanced", "dual": "auto", "implementation": "LinearSVC (linear kernel, one-vs-rest)", "max_iter": 1500, "random_state": 42, "sample_size": 150000, "tol": 0.001}`
- **Notes:** Kernel SVM is impractical at this scale. LinearSVC is trained on a reproducible stratified subset; it does not provide probabilities.

## Per-class validation performance

Precision, recall, and F1 below are computed from each model's actual predictions over all 378,145 validation rows. Supports are validation-set counts; the especially small classes have unstable estimates.

| Model | Class | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| Logistic Regression | BENIGN | 0.997628 | 0.799945 | 0.887916 | 314,368 |
| Logistic Regression | Bot | 0.019433 | 0.982935 | 0.038113 | 293 |
| Logistic Regression | DDoS | 0.923589 | 0.997709 | 0.959219 | 19,202 |
| Logistic Regression | DoS GoldenEye | 0.382503 | 0.974725 | 0.549406 | 1,543 |
| Logistic Regression | DoS Hulk | 0.865818 | 0.974062 | 0.916756 | 25,908 |
| Logistic Regression | DoS Slowhttptest | 0.230963 | 0.936224 | 0.370520 | 784 |
| Logistic Regression | DoS slowloris | 0.165138 | 0.935644 | 0.280728 | 808 |
| Logistic Regression | FTP-Patator | 0.461985 | 0.983146 | 0.628592 | 890 |
| Logistic Regression | Heartbleed | 0.035714 | 1.000000 | 0.068966 | 2 |
| Logistic Regression | Infiltration | 0.000499 | 0.400000 | 0.000997 | 5 |
| Logistic Regression | PortScan | 0.801398 | 0.990767 | 0.886078 | 13,538 |
| Logistic Regression | SSH-Patator | 0.150017 | 0.898551 | 0.257109 | 483 |
| Logistic Regression | Web Attack - Brute Force | 0.008046 | 0.127273 | 0.015135 | 220 |
| Logistic Regression | Web Attack - Sql Injection | 0.000212 | 1.000000 | 0.000425 | 3 |
| Logistic Regression | Web Attack - XSS | 0.013587 | 0.897959 | 0.026768 | 98 |
| Decision Tree | BENIGN | 0.999362 | 0.946000 | 0.971949 | 314,368 |
| Decision Tree | Bot | 0.034270 | 0.911263 | 0.066056 | 293 |
| Decision Tree | DDoS | 0.995590 | 0.999427 | 0.997505 | 19,202 |
| Decision Tree | DoS GoldenEye | 0.985861 | 0.994167 | 0.989997 | 1,543 |
| Decision Tree | DoS Hulk | 0.980858 | 0.994828 | 0.987793 | 25,908 |
| Decision Tree | DoS Slowhttptest | 0.939247 | 0.985969 | 0.962041 | 784 |
| Decision Tree | DoS slowloris | 0.935597 | 0.988861 | 0.961492 | 808 |
| Decision Tree | FTP-Patator | 0.934530 | 0.994382 | 0.963527 | 890 |
| Decision Tree | Heartbleed | 0.666667 | 1.000000 | 0.800000 | 2 |
| Decision Tree | Infiltration | 0.500000 | 0.400000 | 0.444444 | 5 |
| Decision Tree | PortScan | 0.993465 | 0.999335 | 0.996391 | 13,538 |
| Decision Tree | SSH-Patator | 0.148747 | 0.933747 | 0.256615 | 483 |
| Decision Tree | Web Attack - Brute Force | 0.022863 | 0.504545 | 0.043744 | 220 |
| Decision Tree | Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Decision Tree | Web Attack - XSS | 0.057384 | 0.693878 | 0.106002 | 98 |
| Random Forest | BENIGN | 0.999415 | 0.956354 | 0.977410 | 314,368 |
| Random Forest | Bot | 0.034284 | 0.955631 | 0.066194 | 293 |
| Random Forest | DDoS | 0.998024 | 0.999375 | 0.998699 | 19,202 |
| Random Forest | DoS GoldenEye | 0.991597 | 0.994167 | 0.992880 | 1,543 |
| Random Forest | DoS Hulk | 0.987293 | 0.995638 | 0.991448 | 25,908 |
| Random Forest | DoS Slowhttptest | 0.945322 | 0.992347 | 0.968264 | 784 |
| Random Forest | DoS slowloris | 0.992574 | 0.992574 | 0.992574 | 808 |
| Random Forest | FTP-Patator | 0.948663 | 0.996629 | 0.972055 | 890 |
| Random Forest | Heartbleed | 1.000000 | 0.500000 | 0.666667 | 2 |
| Random Forest | Infiltration | 1.000000 | 0.400000 | 0.571429 | 5 |
| Random Forest | PortScan | 0.994486 | 0.999187 | 0.996831 | 13,538 |
| Random Forest | SSH-Patator | 0.244035 | 0.931677 | 0.386764 | 483 |
| Random Forest | Web Attack - Brute Force | 0.040741 | 0.650000 | 0.076676 | 220 |
| Random Forest | Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Random Forest | Web Attack - XSS | 0.161954 | 0.642857 | 0.258727 | 98 |
| K-Nearest Neighbors | BENIGN | 0.996404 | 0.996969 | 0.996686 | 314,368 |
| K-Nearest Neighbors | Bot | 0.793388 | 0.327645 | 0.463768 | 293 |
| K-Nearest Neighbors | DDoS | 0.985449 | 0.998125 | 0.991747 | 19,202 |
| K-Nearest Neighbors | DoS GoldenEye | 0.931358 | 0.835386 | 0.880765 | 1,543 |
| K-Nearest Neighbors | DoS Hulk | 0.983023 | 0.981164 | 0.982093 | 25,908 |
| K-Nearest Neighbors | DoS Slowhttptest | 0.854981 | 0.864796 | 0.859860 | 784 |
| K-Nearest Neighbors | DoS slowloris | 0.857477 | 0.908416 | 0.882212 | 808 |
| K-Nearest Neighbors | FTP-Patator | 0.983108 | 0.980899 | 0.982002 | 890 |
| K-Nearest Neighbors | Heartbleed | 0.000000 | 0.000000 | 0.000000 | 2 |
| K-Nearest Neighbors | Infiltration | 0.000000 | 0.000000 | 0.000000 | 5 |
| K-Nearest Neighbors | PortScan | 0.993855 | 0.991505 | 0.992679 | 13,538 |
| K-Nearest Neighbors | SSH-Patator | 0.950783 | 0.879917 | 0.913978 | 483 |
| K-Nearest Neighbors | Web Attack - Brute Force | 0.666667 | 0.754545 | 0.707889 | 220 |
| K-Nearest Neighbors | Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| K-Nearest Neighbors | Web Attack - XSS | 0.340426 | 0.163265 | 0.220690 | 98 |
| Support Vector Machine (LinearSVC) | BENIGN | 0.996614 | 0.979263 | 0.987862 | 314,368 |
| Support Vector Machine (LinearSVC) | Bot | 0.181281 | 0.627986 | 0.281346 | 293 |
| Support Vector Machine (LinearSVC) | DDoS | 0.976377 | 0.998750 | 0.987437 | 19,202 |
| Support Vector Machine (LinearSVC) | DoS GoldenEye | 0.814997 | 0.965003 | 0.883680 | 1,543 |
| Support Vector Machine (LinearSVC) | DoS Hulk | 0.928864 | 0.972209 | 0.950042 | 25,908 |
| Support Vector Machine (LinearSVC) | DoS Slowhttptest | 0.583960 | 0.891582 | 0.705704 | 784 |
| Support Vector Machine (LinearSVC) | DoS slowloris | 0.475034 | 0.871287 | 0.614847 | 808 |
| Support Vector Machine (LinearSVC) | FTP-Patator | 0.689573 | 0.980899 | 0.809833 | 890 |
| Support Vector Machine (LinearSVC) | Heartbleed | 0.000000 | 0.000000 | 0.000000 | 2 |
| Support Vector Machine (LinearSVC) | Infiltration | 0.000000 | 0.000000 | 0.000000 | 5 |
| Support Vector Machine (LinearSVC) | PortScan | 0.978876 | 0.989216 | 0.984019 | 13,538 |
| Support Vector Machine (LinearSVC) | SSH-Patator | 0.879346 | 0.890269 | 0.884774 | 483 |
| Support Vector Machine (LinearSVC) | Web Attack - Brute Force | 0.041981 | 0.177273 | 0.067885 | 220 |
| Support Vector Machine (LinearSVC) | Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Support Vector Machine (LinearSVC) | Web Attack - XSS | 0.134021 | 0.795918 | 0.229412 | 98 |

## Findings and limitations

- **Best validation candidate by macro F1:** Random Forest (macro F1 = 0.661108; accuracy = 0.962856). This is a validation-based candidate only; the held-out test set remains untouched.
- Random Forest and KNN have similar macro F1, while KNN has the largest accuracy/weighted-F1 scores. Macro F1 is the more informative comparison under this dataset's severe class imbalance.
- KNN was trained on a fixed-seed, stratified 20,000-row subset and evaluated on the complete validation split. Its subset includes at least one sample for each class; rare classes remain poorly represented in that training subset.
- LinearSVC uses a linear one-vs-rest implementation trained on a fixed-seed, stratified 150,000-row subset. Kernel SVM is not computationally practical at 1.76 million rows; LinearSVC does not provide calibrated probabilities.
- Logistic Regression reached its configured 200-iteration limit and emitted an lbfgs convergence warning. Its reported metrics are from its actual fitted estimator, but its coefficients may not be fully converged.
- XGBoost was not trained: `xgboost` is not installed (`No module named 'xgboost'`). Install the optional dependency with `pip install xgboost`, then rerun the training notebook/module to obtain results. No XGBoost metrics or model are claimed.
- Heartbleed, SQL Injection, and Infiltration have only 2, 3, and 5 validation examples respectively. Their class-wise results are indicative, not reliable estimates of generalization.
- CICIDS2017 is an imbalanced 2017 lab dataset using a stratified random split. Residual capture-session autocorrelation and real-world distribution shift limit generalization claims.
- KNN's initial attempt was explicitly recorded as failed because scikit-learn stratification omitted rare classes. The sampler was corrected to allocate at least one row per class, then KNN was retrained and successfully evaluated; final metadata and comparison results reflect the successful rerun.

## Saved experiment artifacts

Under `artifacts/experiments/`, each evaluated model has a Joblib estimator (`<model>.joblib`), metadata/configuration (`<model>_metadata.json`), and validation confusion matrix (`<model>_confusion_matrix.csv`). The directory also contains `model_comparison.json` and `model_comparison.csv`. XGBoost has metadata documenting its missing dependency but no model file.

Validation visualizations generated from the recorded predictions are in `reports/figures/11_model_comparison_metrics.png`, `reports/figures/12_per_class_f1.png`, and `reports/figures/13_validation_confusion_matrices.png`. The notebook reproduces these displays and loads only train/validation data.
