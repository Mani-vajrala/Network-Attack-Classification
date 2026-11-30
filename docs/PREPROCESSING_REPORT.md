# CICIDS2017 Preprocessing Pipeline Report

**Project:** Network Intrusion Detection and Attack Classification  
**Phase:** Data Preprocessing & Pipeline Serialization  
**Notebook:** [`notebooks/03_preprocessing.ipynb`](../notebooks/03_preprocessing.ipynb)  
**Reusable Modules:** [`src/config.py`](../src/config.py), [`src/data_loader.py`](../src/data_loader.py), [`src/preprocessing.py`](../src/preprocessing.py)

---

## 1. Pipeline Overview & Leakage-Prevention Architecture

The preprocessing workflow converts the 8 raw CICIDS2017 `MachineLearningCVE` CSV files (`2,830,743` flows × `79` raw columns) into reproducible, inference-ready feature matrices and audit-tracked splits without modifying any source CSV files or fitting statistics across split boundaries.

### Execution Order (Leakage-Safe Sequence)
1. **Read-Only Loading & Audit Tagging** (`load_raw_cicids2017`): Loads all 8 CSVs in chronological capture order (`Mon` → `Fri-PM-DDoS`), strips header/label whitespace, and attaches `_source_file`, `_session`, `_row_in_file`, `_timestamp_available` (`False`), and `_raw_label`.
2. **Lossless Target Label Normalization** (`normalize_target_labels`): Repairs broken UTF-8 `\ufffd` bytes in the 3 `Web Attack` labels while preserving all **15 original attack categories**.
3. **Target & Feature Separation + Exclusion of Unsuitable Columns** (`get_feature_groups`): Isolates `Label` and audit columns from `X` and excludes constant, duplicate, and leakage-prone features.
4. **Deduplication & Conflict Removal** (`deduplicate_and_resolve_conflicts`): Removes exact duplicate rows and ambiguous conflicting-label feature vectors **prior to splitting**.
5. **Stratified Train / Validation / Test Split** (`split_dataset`): Splits into **70% / 15% / 15%** (`random_state=42`) **before** fitting any imputer, scaler, variance filter, or label encoder.
6. **Train-Only Pipeline Fitting & Transformation** (`build_preprocessor`): Fits `FlowSanitizer` → `ColumnTransformer` → `VarianceThreshold` strictly on `X_train` and transforms `X_train`, `X_val`, and `X_test`.
7. **Artifact Persistence & Inference Parity Verification**: Saves Parquet splits and serialized Scikit-learn artifacts under `dataset/processed/` and validates exact parity on unseen raw-format test inputs.

---

## 2. Step-by-Step Transformations & Rationale

### 2.1 Header Whitespace & Target Label Normalization
- **What was done:** Stripped leading/trailing whitespace from all 79 column names (65 had extra spaces) and from `Label` values; normalized UTF-8 replacement character `\ufffd` in the three `Web Attack` labels using a 1-to-1 reversible map (`Web Attack \ufffd Brute Force` → `Web Attack - Brute Force`, `Web Attack \ufffd XSS` → `Web Attack - XSS`, `Web Attack \ufffd Sql Injection` → `Web Attack - Sql Injection`).
- **Why it is needed:** Eliminates fragile column-name bugs (`' Destination Port'` vs `'Destination Port'`) and broken glyph encodings without merging or inventing attack-stage labels.

### 2.2 Feature Separation & Exclusion of Leakage-Prone / Unsuitable Columns
Out of **78** raw feature columns, **13 features** (plus `Label` and 5 audit columns = 19 total excluded columns) are excluded from `X`, leaving **65 clean behavioral input features**:

| Category | Count | Excluded Columns | Rationale |
|---|---:|---|---|
| **Target & Audit** | 6 | `Label`, `_raw_label`, `_source_file`, `_session`, `_row_in_file`, `_timestamp_available` | Direct target or capture-session provenance (`_source_file` leaks day-to-attack mapping). Stored separately in `y_*.parquet` and `audit_*.parquet`. |
| **Zero-Variance Constants** | 8 | `Bwd PSH Flags`, `Bwd URG Flags`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate` | Constant `0` across all 2,830,743 rows (`nunique == 1`); carry zero predictive signal. |
| **Exact Duplicate Column** | 1 | `Fwd Header Length.1` | Bitwise identical to `Fwd Header Length` across every row due to duplicate raw CSV header. |
| **Leakage-Prone / Testbed Shortcuts** | 4 | `Destination Port`, `Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `min_seg_size_forward` | `Destination Port` is 99.99–100% locked to fixed testbed ports (`80`, `21`, `22`, `444`); `Init_Win_bytes_*` and `min_seg_size_forward` leak attacker/victim OS & tool constants (`29200`, `8192`, `256`), carry `-1` sentinels on 35–51% of rows, and contain 32-bit overflow artifacts. *(Configurable via `exclude_leakage_features` in `get_feature_groups`.)* |

### 2.3 Duplicate & Label-Conflict Resolution (Pre-Split)
- **Initial raw rows:** `2,830,743`
- **Exact duplicate rows removed** (matching all 78 raw features + `Label`, keeping first): **`308,381`** (`10.89%`)
- **Conflicting-label feature rows removed** (identical 78-feature vectors mapped to >1 label, e.g., `BENIGN` vs `PortScan`/`DoS Hulk`): **`1,396`**
- **Clean deduplicated rows retained:** **`2,520,966`**
- **Why it is needed:** Prevents identical records from appearing in both `Train` and `Val`/`Test` (memorization leakage) and removes contradictory ground-truth vectors while preserving 100% of rare classes (`Heartbleed`: 11, `Web Attack - Sql Injection`: 21, `Infiltration`: 36).

### 2.4 Stratified 70% / 15% / 15% Split
Performed **prior to fitting any statistical transformer** (`random_state=42`, `stratify=Label`):
- **`Train` (70%):** `1,764,676` rows
- **`Validation` (15%):** `378,145` rows
- **`Test` (15%):** `378,145` rows

All **15 classes** are preserved in every split (e.g., `Heartbleed`: `8 / 2 / 1`; `Web Attack - Sql Injection`: `15 / 3 / 3`; `Infiltration`: `25 / 5 / 6`).

### 2.5 Stateless Sanitization (`FlowSanitizer`) & Scikit-learn `ColumnTransformer`
Encapsulated inside a single Scikit-learn `Pipeline` (`preprocessor.joblib`) fitted **strictly on `X_train`**:

1. **`FlowSanitizer`** (stateless row-level cleaning):
   - Accepts raw DataFrames (even with unstripped column whitespace) or aligned arrays, enforces the exact 65-column order, casts to `float64`, converts `+inf` and `-inf` (`Flow Bytes/s`, `Flow Packets/s`) to `NaN`, and converts physically invalid negative values (`< 0`, e.g., negative `Flow Duration` or 32-bit overflow `Fwd/Bwd Header Length`) to `NaN`.
2. **`ColumnTransformer`** (3 branches; categorical branch checked & empty for numeric CICIDS2017 inputs):
   - **`continuous` (55 features):**
     - `SimpleImputer(strategy="median")` — uses training-fold medians only; robust to extreme heavy-tailed skew.
     - `Log1pTransformer()` — applies $\ln(1 + \max(x, 0))$ to compress 5–8 orders of magnitude without dropping valid attack outliers (such as DDoS/Heartbleed bursts).
     - `RobustScaler()` — centers by training median and scales by training IQR, avoiding sensitivity to residual extreme tails.
   - **`binary_flags` (10 features):** `Fwd PSH Flags`, `Fwd URG Flags`, `FIN`, `SYN`, `RST`, `PSH`, `ACK`, `URG`, `CWE`, `ECE` → `SimpleImputer(strategy="most_frequent")`, preserving pure `{0, 1}` semantics.
   - **`missing_indicators` (`MissingIndicator(features="missing-only")`):** Emits **9 binary missingness indicator columns** (for `Flow Duration`, `Flow Bytes/s`, `Flow Packets/s`, `Flow IAT Mean`, `Flow IAT Max`, `Flow IAT Min`, `Fwd IAT Min`, `Fwd Header Length`, `Bwd Header Length` — the exact continuous features with `NaN`/`Inf`/negative artifacts in `X_train`), preserving informative zero-duration/anomaly signals (e.g., `DoS Hulk` zero-duration bursts) without distorting continuous magnitudes.
3. **`VarianceThreshold(threshold=0.0)`:** Fitted strictly on `X_train` to guard against any constant post-transform features (`74` total output features retained: `55 continuous + 10 binary flags + 9 missing indicators`).

### 2.6 Categorical Features & Target Encoding
- **Input categorical features:** None (`0`) in `MachineLearningCVE` once `Label` and audit strings are separated (`get_feature_groups` still configures an `OneHotEncoder(handle_unknown="ignore")` branch whenever categorical inputs are supplied).
- **Target encoding (`LabelEncoder`):** Fitted strictly on `y_train` (`label_encoder.joblib`), mapping all 15 original labels alphabetically (`0`–`14`) while saving both string `Label` and integer `label_id` in `y_*.parquet`.

---

## 3. Class Imbalance Strategy

Even after deduplication, severe class imbalance remains (`BENIGN`: `1,467,050` in Train vs. `Heartbleed`: `8` in Train). To prevent validation/test contamination:
- **No resampling on Validation or Test:** `X_val` and `X_test` remain untouched natural distributions.
- **No global pre-split SMOTE:** Oversampling is never run before splitting.
- **Primary strategy — Train-Only Balanced Class Weights:** Computed strictly from `y_train` (`artifacts/feature_metadata.json`) for cost-sensitive training (e.g., `BENIGN`: `0.0802`, `DoS Hulk`: `0.9731`, `DDoS`: `1.3129`, `PortScan`: `1.8621`, `Web Attack - Brute Force`: `114.33`, `Infiltration`: `4,705.80`, `Web Attack - Sql Injection`: `7,843.00`, `Heartbleed`: `14,705.63`).
- **Secondary modeling option:** For algorithms needing synthetic minority support, apply SMOTE / class-capped resampling **strictly inside training folds** during Phase 4.

---

## 4. Saved Outputs & Validation Results

### Artifacts Saved Under `dataset/processed/`
| File | Size | Description |
|---|---:|---|
| `X_train.parquet`, `X_val.parquet`, `X_test.parquet` | 187.42 MB / 41.08 MB / 40.93 MB | Imputed, `log1p`+`RobustScaled` `float32` matrices (`74` features; `0 NaN`, `0 Inf`) |
| `y_train.parquet`, `y_val.parquet`, `y_test.parquet` | 1.01 MB / 0.22 MB / 0.22 MB | Original string `Label` + `label_id` (`0`–`14`) |
| `audit_train.parquet`, `audit_val.parquet`, `audit_test.parquet` | 9.34 MB / 2.23 MB / 2.23 MB | `_source_file`, `_session`, `_row_in_file`, `_timestamp_available`, `_raw_label` |
| `artifacts/preprocessor.joblib` | 0.01 MB | Serialized train-fitted Scikit-learn `Pipeline` for direct raw-flow inference |
| `artifacts/label_encoder.joblib` | <0.01 MB | Serialized train-fitted `LabelEncoder` |
| `artifacts/feature_metadata.json` | 0.01 MB | Input/output schemas, exclusions, dedup stats, label map, and train class weights |

### Validation & Inference Parity Checks Passed
- **Zero invalid outputs:** `X_train_proc`, `X_val_proc`, `X_test_proc` all verified with `NaN = 0`, `Inf = 0`.
- **Target & audit isolation:** Asserted `Label` and all 5 audit columns are absent from `X_*`.
- **Inference parity:** Reloaded `artifacts/preprocessor.joblib` from disk and transformed a raw test slice with simulated leading whitespace (`" Flow Duration"`, etc.) — matched `X_test_proc[:1000]` with **max absolute difference = `0.0`**.
- **Edge-case stress test:** Passed unseen rows injected with `+inf`, `-inf`, and negative duration (`-50.0`) through `preprocess_inference_batch()` — produced valid finite `(3, 74)` output with `0 NaN` and `0 Inf`.
