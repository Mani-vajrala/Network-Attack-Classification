"""Configuration and feature taxonomy for the CICIDS2017 preprocessing pipeline."""

from pathlib import Path
from typing import List, Tuple

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

REQUESTED_RAW_DIR: Path = PROJECT_ROOT / "dataset" / "raw" / "CICIDS2017"
FALLBACK_RAW_DIR: Path = PROJECT_ROOT / "dataset" / "raw" / "MachineLearningCVE"
RAW_DATA_DIR: Path = REQUESTED_RAW_DIR if REQUESTED_RAW_DIR.exists() else FALLBACK_RAW_DIR

PROCESSED_DATA_DIR: Path = PROJECT_ROOT / "dataset" / "processed"
ARTIFACTS_DIR: Path = PROCESSED_DATA_DIR / "artifacts"

# Chronological capture order (Monday -> Friday working hours)
ORDERED_RAW_FILES: List[Tuple[str, str]] = [
    ("Mon", "Monday-WorkingHours.pcap_ISCX.csv"),
    ("Tue", "Tuesday-WorkingHours.pcap_ISCX.csv"),
    ("Wed", "Wednesday-workingHours.pcap_ISCX.csv"),
    ("Thu-AM", "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv"),
    ("Thu-PM", "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv"),
    ("Fri-AM", "Friday-WorkingHours-Morning.pcap_ISCX.csv"),
    ("Fri-PM-Scan", "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv"),
    ("Fri-PM-DDoS", "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"),
]

TARGET_COLUMN: str = "Label"

AUDIT_COLUMNS: List[str] = [
    "_source_file",
    "_session",
    "_row_in_file",
    "_timestamp_available",
    "_raw_label",
]

# 8 zero-variance columns identified in Phase 1 & Phase 2
CONSTANT_FEATURES: List[str] = [
    "Bwd PSH Flags",
    "Bwd URG Flags",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
    "Bwd Avg Bulk Rate",
]

# Bitwise-identical duplicate header renamed by Pandas from 'Fwd Header Length'
DUPLICATE_FEATURES: List[str] = [
    "Fwd Header Length.1",
]

# Leakage-prone / testbed-shortcut features identified in Phase 1 & Phase 2:
# - Destination Port: 99.99-100% locked to specific testbed attack ports (80, 21, 22, 444)
# - Init_Win_bytes_*: TCP stack window constants & -1 sentinels leaking attacker/victim VM
# - min_seg_size_forward: OS/tool stack fingerprint with 32-bit overflow artifacts
LEAKAGE_PRONE_FEATURES: List[str] = [
    "Destination Port",
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "min_seg_size_forward",
]

# Binary {0, 1} TCP flag indicators among active behavioral features
BINARY_FLAG_FEATURES: List[str] = [
    "Fwd PSH Flags",
    "Fwd URG Flags",
    "FIN Flag Count",
    "SYN Flag Count",
    "RST Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "URG Flag Count",
    "CWE Flag Count",
    "ECE Flag Count",
]

# Explicit lossless label normalization mapping (replaces broken UTF-8 \ufffd bytes)
LABEL_CORRUPTION_MAP = {
    "Web Attack \ufffd Brute Force": "Web Attack - Brute Force",
    "Web Attack \ufffd XSS": "Web Attack - XSS",
    "Web Attack \ufffd Sql Injection": "Web Attack - Sql Injection",
}

RANDOM_STATE: int = 42
TRAIN_RATIO: float = 0.70
VAL_RATIO: float = 0.15
TEST_RATIO: float = 0.15
