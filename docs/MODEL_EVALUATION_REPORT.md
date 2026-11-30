# Phase 6 - Detailed Model Evaluation

**Generated:** 2026-11-29T23:07:04+05:30  
**Evaluation split:** validation only. No test split was loaded or evaluated.

## Data and evaluation protocol

- Validation matrix: **378,145 rows x 74 preprocessed `float32` features**.
- Target: **15 original label classes**, mapped by the existing `label_encoder.joblib`.
- Features were already transformed by the saved Phase 3 preprocessing pipeline. No refitting or additional transformation was performed.
- Saved Phase 5 Joblib models and their adjacent `*_metadata.json` records were discovered and loaded from `artifacts/experiments/`.
- Metrics use hard-label predictions over every validation row. Probability outputs are not required; LinearSVC does not expose `predict_proba()`.
- Confusion matrix rows are actual classes and columns are predicted classes. The normalized matrix divides each row by its actual-class support.

### Validation class supports

| Class | Support |
|---|---:|
| BENIGN | 314,368 |
| Bot | 293 |
| DDoS | 19,202 |
| DoS GoldenEye | 1,543 |
| DoS Hulk | 25,908 |
| DoS Slowhttptest | 784 |
| DoS slowloris | 808 |
| FTP-Patator | 890 |
| Heartbleed | 2 |
| Infiltration | 5 |
| PortScan | 13,538 |
| SSH-Patator | 483 |
| Web Attack - Brute Force | 220 |
| Web Attack - Sql Injection | 3 |
| Web Attack - XSS | 98 |

## Model comparison

KNN and LinearSVC used subsets during Phase 5; these measurements are not equivalent full-data training comparisons. The evaluation itself covers the full validation set for each successfully loaded model.

| Model | Status | Training rows | Prediction time (s) | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted precision | Weighted recall | Weighted F1 | `predict_proba` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Logistic Regression | evaluated | 1,764,676 | 0.249 | 0.830364 | 0.337102 | 0.859929 | 0.392448 | 0.967976 | 0.830364 | 0.886867 | True |
| Decision Tree | evaluated | 1,764,676 | 0.133 | 0.954073 | 0.612963 | 0.823094 | 0.636504 | 0.994560 | 0.954073 | 0.972822 | True |
| Random Forest | evaluated | 1,764,676 | 2.956 | 0.962856 | 0.689226 | 0.800429 | 0.661108 | 0.995564 | 0.962856 | 0.978027 | True |
| K-Nearest Neighbors | evaluated | 20,000 | 24.662 | 0.993537 | 0.689128 | 0.645509 | 0.658291 | 0.993349 | 0.993537 | 0.993342 | True |
| Support Vector Machine (LinearSVC) | evaluated | 150,000 | 0.248 | 0.978733 | 0.512062 | 0.675977 | 0.559123 | 0.985289 | 0.978733 | 0.981449 | False |

**Best by validation macro F1:** Random Forest (0.661108).

### Per-class metrics

#### Logistic Regression

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.997628 | 0.799945 | 0.887916 | 314,368 |
| Bot | 0.019433 | 0.982935 | 0.038113 | 293 |
| DDoS | 0.923589 | 0.997709 | 0.959219 | 19,202 |
| DoS GoldenEye | 0.382503 | 0.974725 | 0.549406 | 1,543 |
| DoS Hulk | 0.865818 | 0.974062 | 0.916756 | 25,908 |
| DoS Slowhttptest | 0.230963 | 0.936224 | 0.370520 | 784 |
| DoS slowloris | 0.165138 | 0.935644 | 0.280728 | 808 |
| FTP-Patator | 0.461985 | 0.983146 | 0.628592 | 890 |
| Heartbleed | 0.035714 | 1.000000 | 0.068966 | 2 |
| Infiltration | 0.000499 | 0.400000 | 0.000997 | 5 |
| PortScan | 0.801398 | 0.990767 | 0.886078 | 13,538 |
| SSH-Patator | 0.150017 | 0.898551 | 0.257109 | 483 |
| Web Attack - Brute Force | 0.008046 | 0.127273 | 0.015135 | 220 |
| Web Attack - Sql Injection | 0.000212 | 1.000000 | 0.000425 | 3 |
| Web Attack - XSS | 0.013587 | 0.897959 | 0.026768 | 98 |

#### Decision Tree

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.999362 | 0.946000 | 0.971949 | 314,368 |
| Bot | 0.034270 | 0.911263 | 0.066056 | 293 |
| DDoS | 0.995590 | 0.999427 | 0.997505 | 19,202 |
| DoS GoldenEye | 0.985861 | 0.994167 | 0.989997 | 1,543 |
| DoS Hulk | 0.980858 | 0.994828 | 0.987793 | 25,908 |
| DoS Slowhttptest | 0.939247 | 0.985969 | 0.962041 | 784 |
| DoS slowloris | 0.935597 | 0.988861 | 0.961492 | 808 |
| FTP-Patator | 0.934530 | 0.994382 | 0.963527 | 890 |
| Heartbleed | 0.666667 | 1.000000 | 0.800000 | 2 |
| Infiltration | 0.500000 | 0.400000 | 0.444444 | 5 |
| PortScan | 0.993465 | 0.999335 | 0.996391 | 13,538 |
| SSH-Patator | 0.148747 | 0.933747 | 0.256615 | 483 |
| Web Attack - Brute Force | 0.022863 | 0.504545 | 0.043744 | 220 |
| Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Web Attack - XSS | 0.057384 | 0.693878 | 0.106002 | 98 |

#### Random Forest

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.999415 | 0.956354 | 0.977410 | 314,368 |
| Bot | 0.034284 | 0.955631 | 0.066194 | 293 |
| DDoS | 0.998024 | 0.999375 | 0.998699 | 19,202 |
| DoS GoldenEye | 0.991597 | 0.994167 | 0.992880 | 1,543 |
| DoS Hulk | 0.987293 | 0.995638 | 0.991448 | 25,908 |
| DoS Slowhttptest | 0.945322 | 0.992347 | 0.968264 | 784 |
| DoS slowloris | 0.992574 | 0.992574 | 0.992574 | 808 |
| FTP-Patator | 0.948663 | 0.996629 | 0.972055 | 890 |
| Heartbleed | 1.000000 | 0.500000 | 0.666667 | 2 |
| Infiltration | 1.000000 | 0.400000 | 0.571429 | 5 |
| PortScan | 0.994486 | 0.999187 | 0.996831 | 13,538 |
| SSH-Patator | 0.244035 | 0.931677 | 0.386764 | 483 |
| Web Attack - Brute Force | 0.040741 | 0.650000 | 0.076676 | 220 |
| Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Web Attack - XSS | 0.161954 | 0.642857 | 0.258727 | 98 |

#### K-Nearest Neighbors

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.996404 | 0.996969 | 0.996686 | 314,368 |
| Bot | 0.793388 | 0.327645 | 0.463768 | 293 |
| DDoS | 0.985449 | 0.998125 | 0.991747 | 19,202 |
| DoS GoldenEye | 0.931358 | 0.835386 | 0.880765 | 1,543 |
| DoS Hulk | 0.983023 | 0.981164 | 0.982093 | 25,908 |
| DoS Slowhttptest | 0.854981 | 0.864796 | 0.859860 | 784 |
| DoS slowloris | 0.857477 | 0.908416 | 0.882212 | 808 |
| FTP-Patator | 0.983108 | 0.980899 | 0.982002 | 890 |
| Heartbleed | 0.000000 | 0.000000 | 0.000000 | 2 |
| Infiltration | 0.000000 | 0.000000 | 0.000000 | 5 |
| PortScan | 0.993855 | 0.991505 | 0.992679 | 13,538 |
| SSH-Patator | 0.950783 | 0.879917 | 0.913978 | 483 |
| Web Attack - Brute Force | 0.666667 | 0.754545 | 0.707889 | 220 |
| Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Web Attack - XSS | 0.340426 | 0.163265 | 0.220690 | 98 |

#### Support Vector Machine (LinearSVC)

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| BENIGN | 0.996614 | 0.979263 | 0.987862 | 314,368 |
| Bot | 0.181281 | 0.627986 | 0.281346 | 293 |
| DDoS | 0.976377 | 0.998750 | 0.987437 | 19,202 |
| DoS GoldenEye | 0.814997 | 0.965003 | 0.883680 | 1,543 |
| DoS Hulk | 0.928864 | 0.972209 | 0.950042 | 25,908 |
| DoS Slowhttptest | 0.583960 | 0.891582 | 0.705704 | 784 |
| DoS slowloris | 0.475034 | 0.871287 | 0.614847 | 808 |
| FTP-Patator | 0.689573 | 0.980899 | 0.809833 | 890 |
| Heartbleed | 0.000000 | 0.000000 | 0.000000 | 2 |
| Infiltration | 0.000000 | 0.000000 | 0.000000 | 5 |
| PortScan | 0.978876 | 0.989216 | 0.984019 | 13,538 |
| SSH-Patator | 0.879346 | 0.890269 | 0.884774 | 483 |
| Web Attack - Brute Force | 0.041981 | 0.177273 | 0.067885 | 220 |
| Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Web Attack - XSS | 0.134021 | 0.795918 | 0.229412 | 98 |

## Random Forest deep analysis

### Best and weakest attack classes by F1

BENIGN is excluded from these attack-class rankings.

| Rank | Class | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| Best 1 | DDoS | 0.998024 | 0.999375 | 0.998699 | 19,202 |
| Best 2 | PortScan | 0.994486 | 0.999187 | 0.996831 | 13,538 |
| Best 3 | DoS GoldenEye | 0.991597 | 0.994167 | 0.992880 | 1,543 |
| Best 4 | DoS slowloris | 0.992574 | 0.992574 | 0.992574 | 808 |
| Best 5 | DoS Hulk | 0.987293 | 0.995638 | 0.991448 | 25,908 |
| Weakest 1 | Web Attack - Sql Injection | 0.000000 | 0.000000 | 0.000000 | 3 |
| Weakest 2 | Bot | 0.034284 | 0.955631 | 0.066194 | 293 |
| Weakest 3 | Web Attack - Brute Force | 0.040741 | 0.650000 | 0.076676 | 220 |
| Weakest 4 | Web Attack - XSS | 0.161954 | 0.642857 | 0.258727 | 98 |
| Weakest 5 | SSH-Patator | 0.244035 | 0.931677 | 0.386764 | 483 |

### Frequently misclassified classes

Counts show absolute validation errors; rates help distinguish high-volume BENIGN errors from smaller classes with larger relative error.

| Actual class | Support | Misclassified | Error rate |
|---|---:|---:|---:|
| BENIGN | 314,368 | 13,721 | 0.0436 |
| DoS Hulk | 25,908 | 113 | 0.0044 |
| Web Attack - Brute Force | 220 | 77 | 0.3500 |
| Web Attack - XSS | 98 | 35 | 0.3571 |
| SSH-Patator | 483 | 33 | 0.0683 |
| Bot | 293 | 13 | 0.0444 |
| DDoS | 19,202 | 12 | 0.0006 |
| PortScan | 13,538 | 11 | 0.0008 |
| DoS GoldenEye | 1,543 | 9 | 0.0058 |
| DoS Slowhttptest | 784 | 6 | 0.0077 |

#### Highest attack-class error rates

| Actual class | Support | Misclassified | Error rate |
|---|---:|---:|---:|
| Web Attack - Sql Injection | 3 | 3 | 1.0000 |
| Infiltration | 5 | 3 | 0.6000 |
| Heartbleed | 2 | 1 | 0.5000 |
| Web Attack - XSS | 98 | 35 | 0.3571 |
| Web Attack - Brute Force | 220 | 77 | 0.3500 |
| SSH-Patator | 483 | 33 | 0.0683 |
| Bot | 293 | 13 | 0.0444 |
| DoS Slowhttptest | 784 | 6 | 0.0077 |
| DoS slowloris | 808 | 6 | 0.0074 |
| DoS GoldenEye | 1,543 | 9 | 0.0058 |

### Most common off-diagonal confusion pairs

| Actual | Predicted | Count |
|---|---|---:|
| BENIGN | Bot | 7,887 |
| BENIGN | Web Attack - Brute Force | 3,315 |
| BENIGN | SSH-Patator | 1,391 |
| BENIGN | Web Attack - Sql Injection | 335 |
| BENIGN | DoS Hulk | 325 |
| BENIGN | Web Attack - XSS | 256 |
| DoS Hulk | BENIGN | 100 |
| BENIGN | PortScan | 74 |
| Web Attack - Brute Force | Web Attack - XSS | 63 |
| BENIGN | FTP-Patator | 48 |

### Feature importance

Random Forest exposes impurity-based `feature_importances_`; the top 15 are listed below. These scores describe split-based predictive contribution in this fitted forest and **do not establish causation**.

| Rank | Feature | Importance |
|---:|---|---:|
| 1 | continuous__Bwd Packets/s | 0.03602002 |
| 2 | continuous__Avg Bwd Segment Size | 0.03547210 |
| 3 | continuous__Packet Length Mean | 0.03330627 |
| 4 | continuous__Fwd Packet Length Max | 0.03310592 |
| 5 | continuous__Flow Duration | 0.02964391 |
| 6 | continuous__Total Length of Bwd Packets | 0.02922171 |
| 7 | continuous__Flow IAT Std | 0.02821754 |
| 8 | continuous__Flow IAT Mean | 0.02772748 |
| 9 | continuous__Flow Packets/s | 0.02739220 |
| 10 | continuous__Subflow Bwd Bytes | 0.02732438 |
| 11 | continuous__Bwd Header Length | 0.02731802 |
| 12 | continuous__Subflow Fwd Bytes | 0.02670846 |
| 13 | continuous__Max Packet Length | 0.02591793 |
| 14 | continuous__Bwd Packet Length Mean | 0.02530370 |
| 15 | continuous__Subflow Bwd Packets | 0.02523433 |

## Training-sample and interpretation limitations

- Logistic Regression, Decision Tree, and Random Forest were trained on 1,764,676 rows each.
- KNN was trained on 20,000 rows; LinearSVC was trained on 150,000 rows. Their validation metrics use the full validation set, but training-size differences mean they are not direct full-data training comparisons.
- LinearSVC is a linear one-vs-rest SVM and has no `predict_proba()` method. This workflow evaluates it using `predict()` and does not attempt probability-dependent metrics.
- Logistic Regression's Phase 5 metadata records an lbfgs convergence warning at its 200-iteration limit; this evaluator does not refit or alter that model.
- Heartbleed, Web Attack - Sql Injection, and Infiltration have validation supports of only 2, 3, and 5, respectively. Their class-level metrics are highly uncertain.
- CICIDS2017 is a 2017 controlled-lab dataset with severe class imbalance; random validation performance is not a guarantee of performance on future or production traffic.

## Generated outputs

Metrics and matrices are saved under `artifacts/evaluation/`. Figures:

- `../artifacts/evaluation/model_comparison_macro_f1.png`
- `../artifacts/evaluation/model_comparison_accuracy.png`
- `../artifacts/evaluation/per_class_f1_comparison.png`
- `../artifacts/evaluation/random_forest_confusion_matrix.png`
- `../artifacts/evaluation/random_forest_normalized_confusion_matrix.png`
- `../artifacts/evaluation/random_forest_top_15_feature_importance.png`
- `model_comparison.csv` and `model_comparison.json`
- `per_class_metrics.csv`
- `evaluation_results.json`
- One raw and one row-normalized confusion-matrix CSV per successfully evaluated model
