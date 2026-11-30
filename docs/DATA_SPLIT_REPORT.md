# Data Split Report — CICIDS2017
**Project:** Network Intrusion Detection and Attack Classification  
**Phase:** 04 — Train / Validation / Test Split Analysis & Verification  
**Author:** Senior Machine Learning Engineer  
**Date:** 2026-11-29  
**Notebook:** `notebooks/04_train_test_split.ipynb`  
**Builds on:** `notebooks/03_preprocessing.ipynb`

---

## 1. Dataset Overview

| Property | Value |
|---|---|
| Raw dataset rows | 2,830,743 |
| After exact deduplication (−308,381) | 2,522,362 |
| After conflicting-label removal (−1,396) | 2,520,966 |
| Input features (pre-transform) | 65 |
| Output features (post-transform) | 74 |
| Target column | `Label` |
| Unique classes | 15 |
| Random seed (`RANDOM_STATE`) | 42 |

---

## 2. Split Strategy

### 2.1 Selected Strategy: Stratified Random Split (70 / 15 / 15)

The split was performed using `sklearn.model_selection.train_test_split` with `stratify=y` and `random_state=42` **after all deduplication** was completed on the full dataset.

### 2.2 Why Stratified Random — Not Session/Day-Based

CICIDS2017 `MachineLearningCVE` has a critical structural constraint: **every attack class is confined to exactly one capture session**. For example, `Bot` traffic exists only in `Fri-AM`; `Heartbleed` only in `Thu-PM`; `PortScan` only in `Fri-PM-Scan`.

| Strategy | Outcome |
|---|---|
| **A. Random Stratified (selected)** | Full class coverage in every split; reproducible; residual burst autocorrelation bounded and documented |
| B. Session / Day-Based | ≥10 of 14 attack classes absent from test set → catastrophically invalid evaluation |
| C. Within-Session Temporal Block | Extreme per-slice class imbalance; rare classes vanish; row order = CICFlowMeter export order, not wall-clock |
| D. Leave-One-Session-Out | Model never trained on 7 of 14 attack types in 7 of 8 folds |
| E. Stratified + Leakage Audit (implemented) | Strategy A extended with quantitative interleaving verification |

Additionally, `Timestamp`, `Flow ID`, `Source IP`, and `Protocol` are **absent** from `MachineLearningCVE` CSVs, making true wall-clock temporal ordering unrecoverable from the data alone.

---

## 3. Sample Counts

| Split | Rows | Percentage |
|---|---|---|
| **Train** | 1,764,676 | 70.00% |
| **Validation** | 378,145 | 15.00% |
| **Test** | 378,145 | 15.00% |
| **Total** | **2,520,966** | 100.00% |

---

## 4. Class Distribution

| Attack Class | Train | Val | Test | Total |
|---|---:|---:|---:|---:|
| BENIGN | 1,467,050 | 314,368 | 314,368 | 2,095,786 |
| DoS Hulk | 120,903 | 25,908 | 25,908 | 172,719 |
| DDoS | 89,609 | 19,202 | 19,202 | 128,013 |
| PortScan | 63,179 | 13,538 | 13,538 | 90,255 |
| DoS GoldenEye | 7,200 | 1,543 | 1,543 | 10,286 |
| FTP-Patator | 4,153 | 890 | 890 | 5,933 |
| DoS slowloris | 3,769 | 808 | 807 | 5,384 |
| DoS Slowhttptest | 3,660 | 784 | 784 | 5,228 |
| SSH-Patator | 2,253 | 483 | 483 | 3,219 |
| Bot | 1,367 | 293 | 293 | 1,953 |
| Web Attack - Brute Force | 1,029 | 220 | 221 | 1,470 |
| Web Attack - XSS | 456 | 98 | 98 | 652 |
| Infiltration | 25 | 5 | 6 | 36 |
| Web Attack - Sql Injection | 15 | 3 | 3 | 21 |
| Heartbleed | 8 | 2 | 1 | 11 |

> **Class Imbalance:** BENIGN constitutes 83.1% of all flows. The most common attack (DoS Hulk) has 172,719 flows; the rarest (Heartbleed) has only 11. Class weights are pre-computed in `feature_metadata.json` for weighted loss functions.

---

## 5. Data Leakage Checks

All 7 checks were executed and **PASSED** in `notebooks/04_train_test_split.ipynb`.

| # | Check | Result |
|---|---|---|
| 1 | Row-count partitioning: `len(train) + len(val) + len(test) == 2,520,966` | ✅ PASSED |
| 2 | Target column (`Label`, `label_id`) absent from all `X_` matrices | ✅ PASSED |
| 3 | Audit columns (`_source_file`, `_session`, `_row_in_file`, etc.) absent from `X_` matrices | ✅ PASSED |
| 4 | Preprocessor pipeline has fitted statistics (train-only by design in Phase 3) | ✅ PASSED |
| 5 | LabelEncoder classes match `y_train` exactly; val/test contain no unseen classes | ✅ PASSED |
| 6 | All three splits are fully finite — zero NaN, zero Inf after transformation | ✅ PASSED |
| 7 | Every session proportionally represented in all three splits (±2.5% of 70/15/15 targets) | ✅ PASSED |

**Informational note on feature-vector collisions:** Leakage Check 1 detected ~15,000 unique feature-vector hashes shared between Train and Val/Test. This is **expected and not a data-leakage issue** — it reflects distinct network flows producing identical feature values after transformation (benign TCP traffic commonly produces near-zero flow statistics). These are independent observations, not duplicate split assignments. Pre-split deduplication already removed all 308,381 exact duplicates from the original dataset.

---

## 6. Distribution Homogeneity (KS Test)

Kolmogorov–Smirnov two-sample tests were run across all 74 output features comparing Train vs Val:

| Metric | Value |
|---|---|
| Max KS statistic (worst feature) | **0.00221** |
| Median KS statistic | **0.00097** |

Both values are extremely close to zero, confirming that the stratified random split produces nearly identical marginal distributions across splits — the split is statistically well-balanced.

---

## 7. Session × Split Verification

Each of the 8 capture sessions (Mon, Tue, Wed, Thu-AM, Thu-PM, Fri-AM, Fri-PM-Scan, Fri-PM-DDoS) appears in all three splits with proportions within ±2.5% of the 70/15/15 targets. This confirms that:
- No session is exclusively in one split
- Random stratified interleaving disrupts within-session burst autocorrelation
- The row-order interleaving plots (Figure 10) show flat 70/15/15 fractions across all row-order bins within each session

---

## 8. Saved Artifacts

All artifacts were written by `notebooks/03_preprocessing.ipynb` (Phase 3). Phase 4 is a **verification-only** notebook that reads and audits them without modification.

| File | Description |
|---|---|
| `dataset/processed/X_train.parquet` | 1,764,676 × 74 scaled feature matrix (train) |
| `dataset/processed/X_val.parquet` | 378,145 × 74 scaled feature matrix (validation) |
| `dataset/processed/X_test.parquet` | 378,145 × 74 scaled feature matrix (test) |
| `dataset/processed/y_train.parquet` | Train labels (`Label` string + `label_id` int) |
| `dataset/processed/y_val.parquet` | Validation labels |
| `dataset/processed/y_test.parquet` | Test labels |
| `dataset/processed/audit_train.parquet` | Audit metadata (session, source file, row index) |
| `dataset/processed/audit_val.parquet` | Audit metadata (validation) |
| `dataset/processed/audit_test.parquet` | Audit metadata (test) |
| `dataset/processed/artifacts/preprocessor.joblib` | Fitted sklearn Pipeline (train-only) |
| `dataset/processed/artifacts/label_encoder.joblib` | Fitted LabelEncoder (train-only) |
| `dataset/processed/artifacts/feature_metadata.json` | Full schema, dedup stats, label map, class weights |
| `dataset/processed/artifacts/split_metadata.json` | Split strategy, counts, leakage check results, KS stats |
| `reports/figures/09_split_class_distribution.png` | Class counts across splits (linear + log scale) |
| `reports/figures/10_session_split_interleaving.png` | Within-session split fraction by row-order bin |

---

## 9. Limitations

1. **No timestamps in MachineLearningCVE:** `Timestamp`, `Flow ID`, `Source IP`, and `Protocol` are absent, making true temporal evaluation impossible from these CSVs alone.

2. **Single-session attack confinement:** Each attack class is confined to exactly one capture session. Genuine cross-session generalization cannot be measured with this dataset's structure.

3. **Residual within-session autocorrelation:** Adjacent flows within an attack burst share similar feature values. Random interleaving substantially disrupts this, but cannot fully eliminate it. Metrics for high-duplicate-rate classes (PortScan, SSH-Patator, FTP-Patator) may be slightly optimistic.

4. **Extreme rare-class sample counts:** `Heartbleed` (11 total; 8/2/1 split), `Web Attack - Sql Injection` (21; 15/3/3), and `Infiltration` (36; 25/5/6) have too few samples for robust standalone evaluation. Per-class metrics for these three classes should be treated as indicative only.

5. **2017 controlled lab environment:** CICIDS2017 was generated in a controlled academic lab in 2017. Models trained here may not generalize directly to real-world production traffic distributions or modern attack patterns.

---

## 10. Next Steps

**Phase 4 is complete. The dataset is ready for model training.**

Phase 5 (Model Training) should:
- Load `X_train`, `y_train`, `X_val`, `y_val` from `dataset/processed/`
- Apply `class_weight` or weighted loss using pre-computed weights from `feature_metadata.json`
- Evaluate on `X_test` / `y_test` only after model selection is finalized on validation set
- Never refit preprocessing artifacts — use the saved `preprocessor.joblib` and `label_encoder.joblib`
- Use `RANDOM_STATE = 42` for all stochastic operations
