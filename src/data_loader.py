"""Read-only data loading and header/label sanitization utilities for CICIDS2017."""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.config import LABEL_CORRUPTION_MAP, ORDERED_RAW_FILES, RAW_DATA_DIR, TARGET_COLUMN


def load_raw_cicids2017(
    data_dir: Optional[Path] = None,
    ordered_files: Optional[List[Tuple[str, str]]] = None,
) -> pd.DataFrame:
    """Load all 8 CICIDS2017 CSV files in read-only mode with audit metadata.

    Preserves original CSVs untouched, strips leading/trailing whitespace from
    column headers and target labels, and attaches audit columns tracking
    capture session, source file, within-file row index, and timestamp availability.
    """
    resolved_dir = Path(data_dir) if data_dir is not None else RAW_DATA_DIR
    files_spec = ordered_files if ordered_files is not None else ORDERED_RAW_FILES

    if not resolved_dir.exists():
        raise FileNotFoundError(f"CICIDS2017 directory not found: {resolved_dir}")

    parts: List[pd.DataFrame] = []
    for session_tag, filename in files_spec:
        fpath = resolved_dir / filename
        if not fpath.exists():
            raise FileNotFoundError(f"Expected CICIDS2017 CSV file missing: {fpath}")

        df_part = pd.read_csv(fpath, low_memory=False)
        df_part.columns = [col.strip() for col in df_part.columns]

        if TARGET_COLUMN not in df_part.columns:
            raise KeyError(f"Target column '{TARGET_COLUMN}' missing in {filename}")

        df_part["_raw_label"] = df_part[TARGET_COLUMN].astype(str).str.strip()
        df_part[TARGET_COLUMN] = df_part["_raw_label"]
        df_part["_source_file"] = filename
        df_part["_session"] = session_tag
        df_part["_row_in_file"] = np.arange(len(df_part), dtype=np.int32)
        df_part["_timestamp_available"] = "Timestamp" in df_part.columns
        parts.append(df_part)

    combined = pd.concat(parts, ignore_index=True)
    return combined


def normalize_target_labels(
    df: pd.DataFrame,
    target_col: str = TARGET_COLUMN,
) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Strip whitespace and repair UTF-8 replacement characters in target labels.

    Performs a strictly 1-to-1 reversible normalization of damaged UTF-8 bytes
    while preserving all 15 original attack categories without merging or
    inventing new labels.
    """
    out = df.copy()
    stripped = out[target_col].astype(str).str.strip()
    cleaned = stripped.replace(LABEL_CORRUPTION_MAP)
    out[target_col] = cleaned

    mapping: Dict[str, str] = {}
    for raw_val in sorted(stripped.unique()):
        mapping[raw_val] = LABEL_CORRUPTION_MAP.get(raw_val, raw_val)

    return out, mapping
