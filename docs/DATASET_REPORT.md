# CICIDS2017 Dataset Understanding Report

**Project:** Network Intrusion Detection and Attack Classification  
**Phase:** Dataset Understanding & Quality Audit (Pre-EDA)  
**Source Notebook:** [`notebooks/01_dataset_understanding.ipynb`](../notebooks/01_dataset_understanding.ipynb)

**Official dataset page:** [Canadian Institute for Cybersecurity CICIDS2017](https://www.unb.ca/cic/datasets/ids-2017.html). The source page requests citation of Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,” ICISSP, January 2018. The project owner confirmed redistribution permission for the small dataset-derived test fixtures included in this repository; the full raw dataset is excluded.

---

## 1. Dataset Overview

The **CICIDS2017** dataset (Canadian Institute for Cybersecurity Intrusion Detection Evaluation Dataset, 2017) contains labeled network-flow records extracted from Monday–Friday packet captures (`*.pcap`) using **CICFlowMeter**.

### Storage & Path Verification
- **Requested path:** `dataset/raw/CICIDS2017/` (does **not** exist in the repository).
- **Actual path on disk:** `dataset/raw/MachineLearningCVE/`, which contains the standard 8-file `MachineLearningCVE` CSV release of CICIDS2017.
- **Total files verified:** 8 / 8 expected CSV files (no missing expected files, no unexpected files, no non-CSV files).
- **Combined dataset dimensions:** **2,830,743 rows × 79 columns** (78 numeric flow features + 1 target column `' Label'`), occupying **843.66 MiB** (`884,645,760` bytes) on disk and **~1,855.47 MB** in Pandas memory (`low_memory=False`).
- **Schema consistency:** All 8 CSV files share the **exact same 79 column names in identical order** (`54 int64`, `24 float64`, `1 object`).

> **Important Note on Label Semantics:** The 15 target labels denote distinct traffic classes (benign traffic and 14 specific attack types/subtypes). They do **not** represent chronological attack progression stages.

---

## 2. File-Wise Record Counts & Class Coverage

| # | File Name | Size (MB) | Rows | Columns | Memory (MB) | Labels Present (Counts) |
|---|---|---:|---:|---:|---:|---|
| 1 | `Monday-WorkingHours.pcap_ISCX.csv` | 168.73 | 529,918 | 79 | 347.19 | `BENIGN` (529,918) |
| 2 | `Tuesday-WorkingHours.pcap_ISCX.csv` | 128.82 | 445,909 | 79 | 292.21 | `BENIGN` (432,074), `FTP-Patator` (7,938), `SSH-Patator` (5,897) |
| 3 | `Wednesday-workingHours.pcap_ISCX.csv` | 214.74 | 692,703 | 79 | 454.44 | `BENIGN` (440,031), `DoS Hulk` (231,073), `DoS GoldenEye` (10,293), `DoS slowloris` (5,796), `DoS Slowhttptest` (5,499), `Heartbleed` (11) |
| 4 | `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 49.61 | 170,366 | 79 | 111.75 | `BENIGN` (168,186), `Web Attack  Brute Force` (1,507), `Web Attack  XSS` (652), `Web Attack  Sql Injection` (21) |
| 5 | `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 79.25 | 288,602 | 79 | 189.08 | `BENIGN` (288,566), `Infiltration` (36) |
| 6 | `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 55.62 | 191,033 | 79 | 125.15 | `BENIGN` (189,067), `Bot` (1,966) |
| 7 | `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 73.34 | 286,467 | 79 | 187.99 | `BENIGN` (127,537), `PortScan` (158,930) |
| 8 | `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 73.55 | 225,745 | 79 | 147.66 | `BENIGN` (97,718), `DDoS` (128,027) |
| **Total** | **All 8 Files** | **843.66** | **2,830,743** | **79** | **1,855.47** | **15 unique labels** |

---

## 3. Feature Descriptions & Schema Hygiene

### Header & Formatting Findings
- **Leading/trailing whitespace:** **65 out of 79** raw column names contain leading or trailing spaces (e.g., `' Destination Port'`, `' Flow Duration'`, `' Label'`).
- **Duplicate header name:** `'Fwd Header Length'` appears twice in the raw CSV header; Pandas automatically renames the second occurrence to `' Fwd Header Length.1'`. Both columns are **bitwise identical** across all 2,830,743 rows.
- **Timestamp & network identifiers:** `Timestamp`, `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, and `Protocol` are **absent** from the `MachineLearningCVE` files (unlike the `TrafficLabelling` distribution).

### Feature Groups (78 Raw Features)

| Group | Count | Feature Columns (Stripped Names) | Description |
|---|---:|---|---|
| **1. Port / Service Identifier** | 1 | `Destination Port` | Destination TCP/UDP port number (`int64`, 53,805 unique values). |
| **2. Flow Duration, Packet Counts & Length Statistics** | 22 | `Flow Duration`, `Total Fwd Packets`, `Total Backward Packets`, `Total Length of Fwd Packets`, `Total Length of Bwd Packets`, `Fwd Packet Length Max/Min/Mean/Std`, `Bwd Packet Length Max/Min/Mean/Std`, `Min Packet Length`, `Max Packet Length`, `Packet Length Mean/Std/Variance`, `Down/Up Ratio`, `Average Packet Size`, `Avg Fwd Segment Size`, `Avg Bwd Segment Size` | Bidirectional flow duration (microseconds), packet/byte totals, directional and overall packet-length distributions, and down/up packet ratio. |
| **3. Flow Rate Metrics** | 4 | `Flow Bytes/s`, `Flow Packets/s`, `Fwd Packets/s`, `Bwd Packets/s` | Byte and packet throughput per second over the flow duration. |
| **4. Inter-Arrival Times (IAT)** | 14 | `Flow IAT Mean/Std/Max/Min`, `Fwd IAT Total/Mean/Std/Max/Min`, `Bwd IAT Total/Mean/Std/Max/Min` | Time intervals between consecutive packets overall and in forward/backward directions. |
| **4b. TCP Flag Counts** | 12 | `Fwd PSH Flags`, `Bwd PSH Flags`, `Fwd URG Flags`, `Bwd URG Flags`, `FIN Flag Count`, `SYN Flag Count`, `RST Flag Count`, `PSH Flag Count`, `ACK Flag Count`, `URG Flag Count`, `CWE Flag Count`, `ECE Flag Count` | Counts/indicators of TCP control flags (`Bwd PSH Flags` and `Bwd URG Flags` are constant `0`). |
| **5. Header & Segment Sizes** | 3 | `Fwd Header Length`, `Bwd Header Length`, `Fwd Header Length.1` | Cumulative TCP/IP header bytes in forward and backward directions (`Fwd Header Length.1` is an exact duplicate). |
| **6. Bulk Transfer Metrics** | 6 | `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate` | CICFlowMeter bulk-rate metrics; all 6 are **constant zero** across the entire dataset. |
| **7. Subflow Metrics** | 4 | `Subflow Fwd Packets`, `Subflow Fwd Bytes`, `Subflow Bwd Packets`, `Subflow Bwd Bytes` | Average packets and bytes per subflow in forward and backward directions. |
| **8. TCP Window & Active-Data Counters** | 4 | `Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `act_data_pkt_fwd`, `min_seg_size_forward` | Initial TCP window sizes (`-1` when absent/non-TCP), forward packets with >=1 byte of TCP payload, and minimum forward segment size observed. |
| **9. Active / Idle Flow Timings** | 8 | `Active Mean/Std/Max/Min`, `Idle Mean/Std/Max/Min` | Mean, standard deviation, min, and max duration a flow remained active before going idle, or idle before becoming active again. |

---

## 4. Target Labels & Class Distribution

The target column is `' Label'` (column index 78, `object` dtype), containing **15 unique values**:
- **Benign traffic:** `2,273,097` records (**80.30%**)
- **Combined attacks:** `557,646` records (**19.70%**)

| Rank | Raw Label (`repr`) | Record Count | Share (%) | Capture File |
|---:|---|---:|---:|---|
| 1 | `'BENIGN'` | 2,273,097 | 80.3004% | All 8 files |
| 2 | `'DoS Hulk'` | 231,073 | 8.1630% | Wednesday |
| 3 | `'PortScan'` | 158,930 | 5.6144% | Friday Afternoon (PortScan) |
| 4 | `'DDoS'` | 128,027 | 4.5227% | Friday Afternoon (DDoS) |
| 5 | `'DoS GoldenEye'` | 10,293 | 0.3636% | Wednesday |
| 6 | `'FTP-Patator'` | 7,938 | 0.2804% | Tuesday |
| 7 | `'SSH-Patator'` | 5,897 | 0.2083% | Tuesday |
| 8 | `'DoS slowloris'` | 5,796 | 0.2048% | Wednesday |
| 9 | `'DoS Slowhttptest'` | 5,499 | 0.1943% | Wednesday |
| 10 | `'Bot'` | 1,966 | 0.0695% | Friday Morning |
| 11 | `'Web Attack  Brute Force'` | 1,507 | 0.0532% | Thursday Morning |
| 12 | `'Web Attack  XSS'` | 652 | 0.0230% | Thursday Morning |
| 13 | `'Infiltration'` | 36 | 0.0013% | Thursday Afternoon |
| 14 | `'Web Attack  Sql Injection'` | 21 | 0.0007% | Thursday Morning |
| 15 | `'Heartbleed'` | 11 | 0.0004% | Wednesday |

**Encoding Observation:** The three `Web Attack` labels contain literal UTF-8 replacement character bytes (`0xef 0xbf 0xbd`, U+FFFD ``) stored inside `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` (originally an en-dash corrupted during dataset export). Reading with `cp1252` produces `'Web Attack ï¿½ ...'`, confirming the corruption is baked into the raw CSV bytes.

**Imbalance Ratio:** `BENIGN` (2,273,097) vs `Heartbleed` (11) is **>206,645 : 1**. Even among attack classes, `DoS Hulk` vs `Heartbleed` is **>21,006 : 1**.

---

## 5. Missing Values, Infinite Values & Non-Numeric Audit

### Missing Values (`NaN`)
- Only **1 column** contains missing values: **`Flow Bytes/s`** with **1,358 `NaN` rows** across all 8 files:
  - Wednesday: 1,008 | Tuesday: 201 | Monday: 64 | Friday Morning: 28 | Thursday Morning: 20 | Thursday Afternoon: 18 | Friday PortScan: 15 | Friday DDoS: 4.

### Infinite & Non-Numeric Values
- **Non-numeric feature columns:** **0** (all 78 feature columns parse cleanly as `int64` or `float64`).
- **Infinite values:** Only `+inf` values exist (zero `-inf`):
  - **`Flow Bytes/s`:** **1,509** `+inf` values
  - **` Flow Packets/s`:** **2,867** `+inf` values
- **Root cause:** Exactly **2,867 rows** have `Flow Duration == 0`. Division by zero duration yields `+inf` in `Flow Packets/s` (2,867 rows), and in `Flow Bytes/s` yields either `NaN` (1,358 rows with 0 payload bytes: `0/0`) or `+inf` (1,509 rows with >0 bytes). Note `1,358 + 1,509 = 2,867`.
- **Class breakdown of the 2,867 `NaN`/`Inf` rows:** `BENIGN` (1,777 across all 8 files), `DoS Hulk` (949), `PortScan` (126), `Bot` (10), `FTP-Patator` (3), `DDoS` (2).

### Negative / Integer-Overflow Values
13 numeric features contain negative values:
- **TCP Window Sentinel `-1`:** `Init_Win_bytes_backward` (`1,441,552` rows, min `-1`) and `Init_Win_bytes_forward` (`1,001,189` rows, min `-1`) use `-1` when no window was observed (e.g., UDP/ICMP or unidirectional flows).
- **Negative Duration & IAT Artifacts:** `Flow IAT Min` (2,891 rows, min `-14`), `Flow Duration` (115 rows, min `-13`), `Flow IAT Mean` (115, min `-13`), `Flow IAT Max` (115, min `-13`), `Flow Packets/s` (115, min `-2,000,000`), `Flow Bytes/s` (85, min `-261,000,000`), `Fwd IAT Min` (17, min `-12`).
- **Extreme Negative Header/Segment Overflows:** `Fwd Header Length` and `Fwd Header Length.1` (35 rows, min `-32,212,234,632`), `min_seg_size_forward` (35 rows, min `-536,870,736`), and `Bwd Header Length` (22 rows, min `-1,073,741,304`).

---

## 6. Duplicate Records Analysis

- **Combined exact duplicate rows (all 79 columns):** **308,381 rows (10.89%)** out of 2,830,743.
  - Per-file duplicates total `256,479`, meaning **51,902 additional exact duplicates span across different CSV files** (predominantly `BENIGN` flows).
- **Highest within-class duplication rates:**
  - `SSH-Patator`: 2,678 / 5,897 (**45.41%**)
  - `PortScan`: 68,111 / 158,930 (**42.86%**)
  - `FTP-Patator`: 2,005 / 7,938 (**25.26%**)
  - `DoS Hulk`: 58,224 / 231,073 (**25.20%**)
  - `BENIGN`: 176,613 / 2,273,097 (**7.77%**)
  - `DoS slowloris`: 411 / 5,796 (**7.09%**)
  - `DoS Slowhttptest`: 271 / 5,499 (**4.93%**)
- **Conflicting-label feature duplicates:** **309,079** rows share identical 78-feature vectors (`309,079 - 308,381 = 698`). Specifically, **698 unique feature vectors** (involving **7,020 total rows**) appear with conflicting labels:
  - `BENIGN | PortScan`: 564 feature vectors
  - `BENIGN | DoS Hulk`: 130 feature vectors
  - `BENIGN | DDoS`: 3 feature vectors
  - `BENIGN | DoS slowloris`: 1 feature vector

---

## 7. Excluded Columns & Potential Data Leakage Concerns

### Columns That Must NOT Be Used as Prediction Inputs
1. **`' Label'`** — Target variable.
2. **Capture file / day provenance** (e.g., source CSV filename or day-of-week if added during processing) — Each attack class appears almost exclusively in a single capture session/file.
3. **`' Fwd Header Length.1'`** — Bitwise-identical duplicate of `' Fwd Header Length'`.
4. **8 Zero-variance (constant) columns** (`nunique == 1`, all `0`):
   - `' Bwd PSH Flags'`, `' Bwd URG Flags'`
   - `'Fwd Avg Bytes/Bulk'`, `' Fwd Avg Packets/Bulk'`, `' Fwd Avg Bulk Rate'`
   - `' Bwd Avg Bytes/Bulk'`, `' Bwd Avg Packets/Bulk'`, `'Bwd Avg Bulk Rate'`

### Suspicious Columns & Leakage Risks
1. **`Destination Port` (Shortcut / Testbed-Configuration Leakage):**
   - 100.00% of `DoS GoldenEye`, `DoS Hulk`, `DoS Slowhttptest`, `DoS slowloris`, `Web Attack Brute Force`, `Web Attack XSS`, and `Web Attack Sql Injection` target port `80`.
   - 100.00% (rounded; 4 unique ports total) of `DDoS` top port share is port `80`.
   - 100.00% of `SSH-Patator` targets port `22`; 99.99% of `FTP-Patator` targets port `21`; 100.00% of `Heartbleed` and `Infiltration` target port `444`.
   - A classifier relying heavily on `Destination Port` can memorize testbed service ports rather than generalizable attack dynamics (e.g., Heartbleed on port 443 vs 444, or DoS on HTTPS port 443).
2. **`Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `min_seg_size_forward` (OS / Tool Fingerprinting):**
   - Specific attack tools and victim/attacker VMs produce highly concentrated initial TCP window sizes (e.g., `Init_Win_bytes_forward == 29200` for 96.47% of `Web Attack XSS` and 90.51% of `Web Attack Brute Force`; `8192` for 62.36% of `Bot`; `256` for 54.52% of `DDoS`). These can leak synthetic VM/script identities rather than attack semantics.
3. **Exact & Cross-Split Duplicate Leakage:**
   - With 308,381 exact duplicate rows (including >42% of `PortScan` and >45% of `SSH-Patator`), naive random train/test splitting places identical rows in both train and test sets, artificially inflating evaluation metrics.
4. **`NaN` / `Inf` Sentinel Imputation Risk:**
   - Replacing `+inf` in `Flow Bytes/s` or `Flow Packets/s` with arbitrary large constants creates artificial class-correlated markers (949 `DoS Hulk` flows have `Flow Duration == 0`).

---

## 8. Dataset Limitations & Pre-EDA Action Items

### Key Dataset Limitations
1. **No Timestamps or Flow/Host Identifiers:** Without `Timestamp`, `Flow ID`, or IP addresses in `MachineLearningCVE`, chronological train/test splits and host/session-grouped splits cannot be performed directly from these 8 CSVs alone.
2. **Severe Class Imbalance:** Rare classes (`Heartbleed`: 11, `Sql Injection`: 21, `Infiltration`: 36) have too few samples for reliable multi-fold stratified evaluation or deep minority-class generalization without specialized handling.
3. **Synthetic Testbed Artifacts:** Attacks were generated in a controlled lab over 5 days with fixed attacker/victim hosts, ports, and tools; models must be evaluated with and without port/window shortcut features to gauge true generalization.
4. **CICFlowMeter Bugs:** Negative durations/IATs, 32-bit header-length integer overflows, zero-duration `NaN`/`Inf` rates, and 698 ambiguous feature vectors labeled both `BENIGN` and an attack.

### Issues to Address Before / During EDA & Preprocessing
1. **Path configuration:** Standardize project config to point to `dataset/raw/MachineLearningCVE/` (or document symlink/path mapping).
2. **Column & label sanitization (in downstream pipeline, preserving raw CSVs untouched):** Strip whitespace from all 79 column names, drop the duplicate `Fwd Header Length.1` and 8 zero-variance columns, and normalize the corrupted `Web Attack  ...` label strings.
3. **Decide policy for `NaN`/`Inf` and negative/overflow values** (2,867 zero-duration rows, 115 negative-duration rows, 35 header-length overflow rows).
4. **Decide deduplication & split strategy** to prevent the 308,381 duplicate rows and 698 conflicting-label groups from leaking across train/validation/test splits.
5. **Evaluate feature-ablation sensitivity** for `Destination Port` and `Init_Win_bytes_*` during EDA before finalizing the modeling feature set.
