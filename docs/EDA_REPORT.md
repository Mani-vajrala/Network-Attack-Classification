# CICIDS2017 Exploratory Data Analysis (EDA) Report

**Project:** Network Intrusion Detection and Attack Classification  
**Phase:** Exploratory Data Analysis (Read-Only — No Model Training, No Source Data Modification)  
**Source Notebook:** [`notebooks/02_eda.ipynb`](../notebooks/02_eda.ipynb)  
**Prerequisite Audit:** [`notebooks/01_dataset_understanding.ipynb`](../notebooks/01_dataset_understanding.ipynb) & [`docs/DATASET_REPORT.md`](DATASET_REPORT.md)

---

## 1. Dataset Loading, Dimensions & Data Types

- **Source Location:** All 8 original `*.pcap_ISCX.csv` files were loaded from `dataset/raw/MachineLearningCVE/` (since `dataset/raw/CICIDS2017/` does not exist in the workspace) in chronological capture order (Monday → Friday) and combined safely in memory without modifying any files on disk.
- **Combined Dimensions:** **2,830,743 rows × 79 raw columns** (78 numeric flow features + 1 `Label` target column), consuming **2,642.34 MB** in memory with temporary audit columns (`_source_file`, `_session`, `_row_in_file`, `Label_display`, `Traffic_Type`).
- **Feature Data Types:**
  - `int64`: **54** feature columns
  - `float64`: **24** feature columns
  - `object`: **1** target column (`Label`)
- **Active Feature Count:** Out of 78 raw feature columns, **8** are zero-variance constants (`Bwd PSH Flags`, `Bwd URG Flags`, and all 6 `*Avg */Bulk` columns) and **1** (`Fwd Header Length.1`) is a bitwise-identical duplicate of `Fwd Header Length`, leaving **69 active, non-constant, non-duplicate numeric features** for EDA.

---

## 2. Traffic & Attack-Category Distributions (Class Imbalance)

### Benign vs. Malicious Split
| Traffic Type | Flow Count | Share (%) |
|---|---:|---:|
| **Benign** (`BENIGN`) | 2,273,097 | 80.30% |
| **Malicious** (14 attack classes) | 557,646 | 19.70% |

**Figure:** [`reports/figures/01_benign_vs_malicious.png`](../reports/figures/01_benign_vs_malicious.png)

Across the 8 capture sessions, malicious share varies dramatically by day/file:
- **Mon:** 529,918 flows (**0.00%** malicious — exclusively benign baseline)
- **Tue:** 445,909 flows (**3.10%** malicious — `FTP-Patator`, `SSH-Patator`)
- **Wed:** 692,703 flows (**36.48%** malicious — `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `Heartbleed`)
- **Thu-AM:** 170,366 flows (**1.28%** malicious — Web Attacks)
- **Thu-PM:** 288,602 flows (**0.01%** malicious — `Infiltration`: 36 flows)
- **Fri-AM:** 191,033 flows (**1.03%** malicious — `Bot`)
- **Fri-PM-Scan:** 286,467 flows (**55.48%** malicious — `PortScan`)
- **Fri-PM-DDoS:** 225,745 flows (**56.71%** malicious — `DDoS`)

### Individual Attack-Category Imbalance
**Figure:** [`reports/figures/02_attack_category_distribution.png`](../reports/figures/02_attack_category_distribution.png)

1. **Top-3 attack dominance:** `DoS Hulk` (`231,073`, 41.44% of attacks), `PortScan` (`158,930`, 28.50%), and `DDoS` (`128,027`, 22.96%) together account for **92.90%** (`518,030 / 557,646`) of all malicious flows.
2. **Moderate-volume attacks (1k–11k):** `DoS GoldenEye` (`10,293`), `FTP-Patator` (`7,938`), `SSH-Patator` (`5,897`), `DoS slowloris` (`5,796`), `DoS Slowhttptest` (`5,499`), `Bot` (`1,966`), and `Web Attack - Brute Force` (`1,507`).
3. **Critically rare classes (<1,000):** `Web Attack - XSS` (`652`), `Infiltration` (`36`, imbalance **63,141.6:1** vs `BENIGN`), `Web Attack - Sql Injection` (`21`, **108,242.7:1**), and `Heartbleed` (`11`, **206,645.2:1**).

**Implication:** Accuracy alone is wholly unsuitable for evaluation. Multi-class modeling will require macro-averaged F1 / PR-AUC, stratified cross-validation (carefully constrained on classes with 11–36 rows), and deliberate handling of extreme minority classes.

---

## 3. Data Quality: Missing Values, Infinities, Negatives & Duplicates

**Figure:** [`reports/figures/03_missing_inf_and_duplicates.png`](../reports/figures/03_missing_inf_and_duplicates.png)

### Missing (`NaN`) & Infinite (`+inf`) Values
- **Affected rows:** Exactly **2,867 rows** (`0.101%` of dataset), all occurring when `Flow Duration == 0`:
  - `Flow Packets/s` is `+inf` on all **2,867** rows.
  - `Flow Bytes/s` is `NaN` on **1,358** rows (`0/0`) and `+inf` on **1,509** rows (`>0 bytes / 0 duration`).
- **Session concentration:** `Wed` accounts for **1,297** of these rows (`1,008` `NaN` + `289` `+inf`), followed by `Mon` (`437`) and `Fri-PM-Scan` (`371`). Importantly, **949** of the `Wed` zero-duration rows belong to `DoS Hulk`, so blindly dropping or naively imputing them carries class-bias implications.

### Duplicate Records
- **Exact duplicate rows (all 79 columns):** **308,381** rows (**10.89%** of the dataset).
- **Class-level duplication rates are highly uneven:**
  - `SSH-Patator`: **45.41%** (`2,678 / 5,897`)
  - `PortScan`: **42.86%** (`68,111 / 158,930`)
  - `FTP-Patator`: **25.26%** (`2,005 / 7,938`)
  - `DoS Hulk`: **25.20%** (`58,224 / 231,073`)
  - `BENIGN`: **7.77%** (`176,613 / 2,273,097`)
- Plus **698** unique feature vectors (`7,020` rows) exhibit conflicting labels across `BENIGN` and an attack (`PortScan`, `DoS Hulk`, `DDoS`, `DoS slowloris`).

---

## 4. Numerical Feature Distributions & Outlier Analysis

**Figures:**
- [`reports/figures/04_numerical_feature_distributions.png`](../reports/figures/04_numerical_feature_distributions.png)
- [`reports/figures/05_selected_feature_boxplots.png`](../reports/figures/05_selected_feature_boxplots.png)

### Key Distributional & Outlier Observations (Full Dataset, Finite Values)
| Feature | Min | Median | 99th Pct | Max | IQR Outliers (%) | Skewness |
|---|---:|---:|---:|---:|---:|---:|
| `Flow Duration` | -13.0 | 31,316.0 | 117,777,600 | 120,000,000 | 18.81% (`532,586`) | 2.16 |
| `Total Fwd Packets` | 1.0 | 2.0 | 48.0 | 219,759 | 11.75% (`332,693`) | 244.38 |
| `Total Backward Packets` | 0.0 | 2.0 | 57.0 | 291,922 | 10.89% (`308,291`) | 244.68 |
| `Total Length of Fwd Packets` | 0.0 | 62.0 | 11,595 | 12,900,000 | 15.79% (`446,972`) | 805.57 |
| `Flow Bytes/s` | -261,000,000 | 4,586.6 | 12,333,333 | 2,071,000,000 | 18.78% (`530,949`) | 46.39 |
| `Flow Packets/s` | -2,000,000 | 109.48 | 2,000,000 | 4,000,000 | 10.74% (`303,700`) | 5.52 |
| `Packet Length Mean` | 0.0 | 57.20 | 1,292.56 | 3,337.14 | 16.35% (`462,792`) | 2.40 |
| `Flow IAT Mean` | -13.0 | 11,438.84 | 21,400,000 | 120,000,000 | 20.26% (`573,536`) | 8.97 |
| `Init_Win_bytes_forward` | -1.0 | 251.0 | 65,535 | 65,535 | 15.51% (`439,029`) | 2.56 |

- **Extreme right-skew & heavy tails:** Packet counts (`Total Fwd/Backward Packets`, skew `>244`) and byte totals (`Total Length of Fwd Packets`, skew `805.57`) span **5–7 orders of magnitude**, making unscaled linear models or standard mean/std scaling highly sensitive to outliers unless `log1p` / quantile / robust scaling or tree-based models are used.
- **Multi-modality & distinct class regimes (Boxplots):**
  - `PortScan`: Ultra-short duration (median `~50–65 µs`), typically 1–2 forward packets, tiny packet sizes.
  - `DoS Hulk`, `DDoS`, `DoS GoldenEye`: High `Bwd Packet Length Mean` (`log10` > 3.0, ~1,000+ bytes) and long flow durations (`10^6`–`10^8 µs`).
  - `Web Attack - Brute Force`: Tightly clustered `Flow Duration` around ~5–6 seconds (`log10` ~6.7) with high-length outliers.
- **Negative / overflow anomalies:** `Flow Duration` has 115 negative rows (down to `-13`), `Flow Bytes/s` down to `-2.61e8`, `Init_Win_bytes_forward` has `-1` on ~35.4% of rows (`1,001,189`), and `Fwd Header Length` / `min_seg_size_forward` contain 35 rows with 32-bit overflow magnitudes (`-3.22e10`, `-5.37e8`).

---

## 5. Correlation Analysis & Multicollinearity

**Figure:** [`reports/figures/06_correlation_heatmap.png`](../reports/figures/06_correlation_heatmap.png)

Across all **2,346** active feature pairs:
- **38 pairs** have `|r| >= 0.95`
- **70 pairs** have `|r| >= 0.90`

### Exact & Near-Exact Redundant Feature Pairs (`|r| >= 0.99`)
1. **Exact `r = 1.000000` (7 pairs):**
   - `Total Fwd Packets` ↔ `Subflow Fwd Packets`
   - `Total Backward Packets` ↔ `Subflow Bwd Packets`
   - `Total Length of Bwd Packets` ↔ `Subflow Bwd Bytes`
   - `Fwd Packet Length Mean` ↔ `Avg Fwd Segment Size`
   - `Bwd Packet Length Mean` ↔ `Avg Bwd Segment Size`
   - `Fwd PSH Flags` ↔ `SYN Flag Count`
   - `Fwd URG Flags` ↔ `CWE Flag Count`
2. **Near-exact `|r| > 0.99`:**
   - `Total Length of Fwd Packets` ↔ `Subflow Fwd Bytes` (`r = 0.999999`)
   - `Total Fwd Packets` ↔ `Total Backward Packets` (`r = 0.999070`)
   - `Flow Duration` ↔ `Fwd IAT Total` (`r = 0.998560`)
   - `Flow IAT Max` ↔ `Fwd IAT Max` (`r = 0.998084`)
   - `RST Flag Count` ↔ `ECE Flag Count` (`r = 0.997820`)
   - `Packet Length Mean` ↔ `Average Packet Size` (`r = 0.997790`)
   - `Idle Mean` ↔ `Idle Max` (`r = 0.990387`) & `Idle Min` (`r = 0.990215`)

**Implication:** Heavy structural multicollinearity exists across subflow vs. total counts, segment vs. packet-length means, flag aliases, and IAT/Idle statistics. Linear, distance-based, and neural models (and feature-importance interpretations) benefit from pruning exact-collinear duplicates.

---

## 6. Discriminative Network Features & Class Signatures

**Figure:** [`reports/figures/07_important_feature_comparisons.png`](../reports/figures/07_important_feature_comparisons.png)

Ranked purely statistically by multi-class explained variance ratio ($\eta^2 = \text{SS}_{\text{between}} / \text{SS}_{\text{total}}$) across the 15 classes (no ML model trained):
1. `Bwd Packet Length Std` ($\eta^2 = 0.4719$, binary $\eta^2 = 0.2603$)
2. `Bwd Packet Length Mean` & `Avg Bwd Segment Size` ($\eta^2 = 0.4537$)
3. `Bwd Packet Length Max` ($\eta^2 = 0.4492$)
4. `Packet Length Std` ($\eta^2 = 0.4260$)
5. `Fwd IAT Std` ($\eta^2 = 0.4149$)
6. `Max Packet Length` ($\eta^2 = 0.3959$) & `Packet Length Variance` ($\eta^2 = 0.3920$)
7. `Idle Min` (`0.3771`), `Idle Mean` (`0.3762`), `Idle Max` (`0.3642`)
8. `Average Packet Size` (`0.3696`), `Packet Length Mean` (`0.3658`)
9. `Flow IAT Max` (`0.3564`), `Fwd IAT Max` (`0.3558`), `Flow IAT Std` (`0.2720`)
10. TCP Flags: `PSH Flag Count` (`0.1742`), `FIN Flag Count` (`0.1266`)

### Distinct Behavioral Signatures Observed
- **Volumetric / HTTP DoS (`DoS Hulk`, `DDoS`, `DoS GoldenEye`):** Strongly elevated backward packet sizes (`+1.55` to `+2.10` SD) and high `Flow IAT Max` / `Idle Mean` (`DoS Hulk` `+1.94` / `+2.02` SD).
- **Slow-rate DoS (`DoS slowloris`, `DoS Slowhttptest`):** High `Flow IAT Max` (`+1.27`, `+1.22` SD), elevated `SYN Flag Count` (`+1.29` SD for slowloris), and elevated `PSH Flag Count`.
- **Heartbleed (11 flows):** Extreme `Bwd Packet Length Mean` (`+5.84` SD) and `Packet Length Variance` (`+3.37` SD), reflecting oversized TLS heartbeat response payloads.
- **Brute-Force & Infiltration (`FTP-Patator`, `Infiltration`):** Strongly elevated `SYN Flag Count` (`+2.14` and `+2.42` SD).
- **Web Attacks (`Brute Force`, `XSS`):** High `PSH Flag Count` (`+1.33`, `+1.46` SD) combined with strong `Init_Win_bytes_forward` concentration (`+1.36`, `+1.48` SD — a testbed/tool-stack artifact).

---

## 7. Capture-Session & Row-Sequence Traffic Patterns

**Figure:** [`reports/figures/08_session_traffic_patterns.png`](../reports/figures/08_session_traffic_patterns.png)

- **Timestamp Limitation:** Explicit `Timestamp` and IP/Flow ID columns do not exist in `MachineLearningCVE`.
- **Chronological Session Shifts:** Median flow duration drops sharply to **65 µs** during `Fri-PM-Scan` (`PortScan`) and **307 µs** during `Thu-PM` (`Infiltration` session), compared to **~31 ms** on benign/morning sessions (`Mon`, `Tue`, `Thu-AM`, `Fri-AM`), and surges to **1,452.3 ms** during `Fri-PM-DDoS`.
- **Within-File Attack Burst Clustering:** Binning each attack CSV into 20 quantiles of row position (`0% → 100%`) shows strong contiguous bursts in capture order:
  - `Wed`: Malicious share spikes above **90%** between ~10% and ~45% of the file.
  - `Fri-PM-Scan`: Malicious share stays **~90–99%** between ~35% and ~80% of the file.
  - `Fri-PM-DDoS`: Malicious share surges to **60–85%** between ~10% and ~85% of the file.
  - This confirms that row order within each CSV reflects capture time bursts, and random row splitting without deduplication/grouping can leak temporally adjacent burst flows.

---

## 8. Preprocessing Recommendations (For Next Phase)

1. **Header & Label Hygiene:**
   - Strip leading/trailing whitespace from all 79 column names.
   - Normalize the corrupted UTF-8 `\ufffd` character in `Web Attack` labels to standard names (`Web Attack - Brute Force`, `Web Attack - XSS`, `Web Attack - Sql Injection`).
2. **Column Removal (Zero-Variance & Exact Redundancy):**
   - Drop the **8** constant all-zero columns (`Bwd PSH Flags`, `Bwd URG Flags`, and the 6 `Bulk` columns).
   - Drop `Fwd Header Length.1` (bitwise duplicate of `Fwd Header Length`).
   - Optionally prune exact `r = 1.00` collinear aliases (`Subflow Fwd Packets`, `Subflow Bwd Packets`, `Subflow Bwd Bytes`, `Avg Fwd Segment Size`, `Avg Bwd Segment Size`, `CWE Flag Count`, `Fwd PSH Flags`) for linear/distance/neural models.
3. **Invalid / `NaN` / `Inf` / Overflow Value Handling:**
   - Explicitly handle the **2,867** zero-duration flows (`NaN`/`+inf` in `Flow Bytes/s` and `Flow Packets/s`) — either drop after documenting or treat via zero-duration indicator + domain-consistent imputation (avoiding arbitrary sentinel constants that correlate with `DoS Hulk`).
   - Inspect and clean/filter the **115** negative `Flow Duration` rows and **35** extreme 32-bit overflow header/segment length rows; treat `-1` in `Init_Win_bytes_*` as a missing/unobserved TCP window flag rather than a numeric magnitude `-1`.
4. **Deduplication & Leakage-Safe Splitting:**
   - Deduplicate exact duplicate rows (**308,381** rows, 10.89%) **before** train/validation/test splitting, and resolve or drop the **698** conflicting-label feature vectors (`7,020` rows).
   - Never use `_source_file` / session identifiers as model inputs.
5. **Distributional Scaling & Class Imbalance Strategy:**
   - Apply `log1p` / `QuantileTransformer` / `RobustScaler` (fit strictly on training folds) for non-tree models due to extreme right-skew (`skew > 800`).
   - Run **ablation experiments** with and without shortcut/testbed-fingerprinting features (`Destination Port`, `Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `min_seg_size_forward`) to separate true behavioral intrusion detection from port/VM memorization.
   - Address extreme class imbalance (`Heartbleed`: 11, `Sql Injection`: 21, `Infiltration`: 36) via class-weighted losses, stratified evaluation, and/or grouping/specialized minority evaluation rather than naive oversampling before splitting.
