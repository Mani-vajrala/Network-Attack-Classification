"""Create a finite, raw-feature CSV sample from a CICIDS2017 source CSV."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = (
    PROJECT_ROOT
    / "dataset"
    / "raw"
    / "MachineLearningCVE"
    / "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"
)
DEFAULT_OUTPUT = PROJECT_ROOT / "dataset" / "testing" / "ddos_batch_test.csv"
DEFAULT_METADATA = (
    PROJECT_ROOT / "dataset" / "processed" / "artifacts" / "feature_metadata.json"
)
DEFAULT_METADATA_URL = "http://127.0.0.1:8001/api/v1/metadata"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Select the first N finite CICIDS2017 rows and write exactly "
            "the API's raw input features."
        )
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--rows", type=int, default=100)
    parser.add_argument("--metadata-url", default=DEFAULT_METADATA_URL)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="allow replacing an existing output file",
    )
    return parser.parse_args()


def load_feature_names(metadata_url: str) -> tuple[list[str], str]:
    try:
        with urlopen(metadata_url, timeout=3) as response:
            metadata: dict[str, Any] = json.load(response)
        feature_names = metadata.get("request_feature_names")
        if not isinstance(feature_names, list):
            raise ValueError("metadata endpoint omitted request_feature_names")
        source = f"API metadata ({metadata_url})"
    except (OSError, URLError, TimeoutError, json.JSONDecodeError, ValueError):
        with DEFAULT_METADATA.open(encoding="utf-8") as file:
            metadata = json.load(file)
        continuous_names = metadata.get("continuous_features_55")
        binary_names = metadata.get("binary_flag_features_10")
        if isinstance(continuous_names, list) and isinstance(binary_names, list):
            feature_names = continuous_names + binary_names
        else:
            feature_names = metadata.get("input_features_65")
        if not isinstance(feature_names, list):
            raise ValueError(
                "Fallback metadata does not contain a recognized 65-feature schema: "
                f"{DEFAULT_METADATA}"
            )
        source = f"project metadata ({DEFAULT_METADATA})"

    names = [str(name) for name in feature_names]
    if len(names) != 65 or len(set(names)) != 65:
        raise ValueError(
            f"Expected 65 unique raw feature names, got {len(names)}"
        )
    return names, source


def main() -> int:
    args = parse_args()
    if args.rows < 1:
        raise ValueError("--rows must be a positive integer")
    if not args.source.is_file():
        raise FileNotFoundError(f"Source CSV does not exist: {args.source}")
    if args.output.exists() and not args.overwrite:
        raise FileExistsError(
            f"Output already exists; pass --overwrite to replace it: {args.output}"
        )

    feature_names, metadata_source = load_feature_names(args.metadata_url)

    header = pd.read_csv(args.source, nrows=0, encoding="utf-8-sig").columns.tolist()
    normalized_to_source: dict[str, str] = {}
    duplicate_names: list[str] = []
    for source_name in header:
        normalized = str(source_name).strip()
        if normalized in normalized_to_source:
            duplicate_names.append(normalized)
        normalized_to_source[normalized] = source_name
    if duplicate_names:
        raise ValueError(
            "Source CSV has duplicate column names after whitespace normalization: "
            + ", ".join(sorted(set(duplicate_names)))
        )

    missing = [name for name in feature_names if name not in normalized_to_source]
    if missing:
        raise ValueError(
            "Source CSV is missing required API features: " + ", ".join(missing)
        )

    source_columns = [normalized_to_source[name] for name in feature_names]
    selected_rows: list[list[str]] = []
    skipped_nonfinite = 0
    chunks = pd.read_csv(
        args.source,
        usecols=source_columns,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        chunksize=20_000,
    )
    for chunk in chunks:
        chunk.columns = [str(name).strip() for name in chunk.columns]
        chunk = chunk[feature_names]
        numeric = chunk.apply(pd.to_numeric, errors="coerce")
        valid_mask = numeric.notna().all(axis=1)
        valid_mask &= numeric.apply(
            lambda column: column.map(
                lambda value: math.isfinite(float(value)) if pd.notna(value) else False
            )
        ).all(axis=1)

        valid_positions = [
            position for position, valid in enumerate(valid_mask.tolist()) if valid
        ]
        remaining = args.rows - len(selected_rows)
        if len(valid_positions) >= remaining:
            last_selected_position = valid_positions[remaining - 1]
            skipped_nonfinite += int(
                (~valid_mask.iloc[: last_selected_position + 1]).sum()
            )
            chosen_positions = valid_positions[:remaining]
        else:
            skipped_nonfinite += int((~valid_mask).sum())
            chosen_positions = valid_positions

        for position in chosen_positions:
            row = chunk.iloc[position][feature_names]
            selected_rows.append([str(value) for value in row.tolist()])
        if len(selected_rows) == args.rows:
            break

    if len(selected_rows) != args.rows:
        raise ValueError(
            f"Found only {len(selected_rows)} finite rows; {args.rows} requested"
        )

    output_frame = pd.DataFrame(selected_rows, columns=feature_names)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output_frame.to_csv(args.output, index=False)

    verified = pd.read_csv(args.output, dtype=str, keep_default_na=False)
    if list(verified.columns) != feature_names:
        raise RuntimeError("Written CSV columns do not match API metadata")
    if len(verified) != args.rows or verified.shape[1] != 65:
        raise RuntimeError("Written CSV has an unexpected shape")
    verified_numeric = verified.apply(pd.to_numeric, errors="coerce")
    if verified_numeric.isna().any().any():
        raise RuntimeError("Written CSV contains a non-numeric feature value")
    if not verified_numeric.map(
        lambda value: math.isfinite(float(value))
    ).all().all():
        raise RuntimeError("Written CSV contains a non-finite feature value")

    print(f"Source filename: {args.source.name}")
    print(f"Metadata source: {metadata_source}")
    print(f"Rows selected: {len(verified)}")
    print(f"Columns: {verified.shape[1]}")
    if metadata_source.startswith("API metadata"):
        print("All 65 feature names match API metadata: Yes")
    else:
        print(
            "All 65 feature names match project metadata API schema: "
            "Yes (API metadata unavailable)"
        )
    print(f"All values finite and numeric: Yes")
    print(f"Invalid source rows skipped before selection: {skipped_nonfinite}")
    print(f"Output path: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, FileExistsError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
