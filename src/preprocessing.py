"""Leakage-free Scikit-learn preprocessing pipeline for CICIDS2017 network flows."""

from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import MissingIndicator, SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, RobustScaler
from sklearn.utils.class_weight import compute_class_weight

from src.config import (
    AUDIT_COLUMNS,
    BINARY_FLAG_FEATURES,
    CONSTANT_FEATURES,
    DUPLICATE_FEATURES,
    LEAKAGE_PRONE_FEATURES,
    RANDOM_STATE,
    TARGET_COLUMN,
    TEST_RATIO,
    TRAIN_RATIO,
    VAL_RATIO,
)


class FlowSanitizer(BaseEstimator, TransformerMixin):
    """Stateless row-level sanitizer for raw or cleaned CICIDS2017 feature inputs.

    Accepts a DataFrame (even with unstripped column names) or aligned ndarray,
    enforces exact feature column ordering, converts +/-inf to NaN, and converts
    physically impossible negative values in non-negative flow columns to NaN so
    they are imputed solely from training-fold statistics.
    """

    def __init__(
        self,
        feature_names: Sequence[str],
        non_negative_cols: Optional[Sequence[str]] = None,
    ) -> None:
        self.feature_names = list(feature_names)
        self.non_negative_cols = (
            list(non_negative_cols) if non_negative_cols is not None else list(feature_names)
        )

    def fit(self, X: Union[pd.DataFrame, np.ndarray], y: Optional[Sequence] = None):
        self.n_features_in_ = len(self.feature_names)
        self.feature_names_in_ = np.asarray(self.feature_names, dtype=object)
        return self

    def transform(self, X: Union[pd.DataFrame, np.ndarray]) -> pd.DataFrame:
        if isinstance(X, pd.DataFrame):
            df = X.copy()
            df.columns = [str(c).strip() for c in df.columns]
            missing_cols = [c for c in self.feature_names if c not in df.columns]
            if missing_cols:
                raise ValueError(f"Missing expected feature columns at transform time: {missing_cols}")
            df = df[self.feature_names].copy()
        else:
            arr = np.asarray(X)
            if arr.ndim != 2 or arr.shape[1] != len(self.feature_names):
                raise ValueError(
                    f"Expected 2D array with {len(self.feature_names)} columns, got {arr.shape}"
                )
            df = pd.DataFrame(arr, columns=self.feature_names)

        for col in self.feature_names:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(np.float64)

        df.replace([np.inf, -np.inf], np.nan, inplace=True)

        for col in self.non_negative_cols:
            if col in df.columns:
                mask = df[col] < 0
                if mask.any():
                    df.loc[mask, col] = np.nan

        return df

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        return np.asarray(self.feature_names, dtype=object)


class Log1pTransformer(BaseEstimator, TransformerMixin):
    """Applies np.log1p to non-negative continuous flow features to stabilize skew."""

    def fit(self, X: np.ndarray, y: Optional[Sequence] = None):
        arr = np.asarray(X)
        self.n_features_in_ = arr.shape[1]
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        return np.log1p(np.clip(arr, 0.0, None))

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        if input_features is not None:
            return np.asarray(input_features, dtype=object)
        return np.asarray([f"f{i}" for i in range(self.n_features_in_)], dtype=object)


def get_feature_groups(
    all_columns: Iterable[str],
    exclude_leakage_features: bool = True,
) -> Dict[str, List[str]]:
    """Classify dataset columns into model inputs, excluded columns, and transformer branches."""
    cols = [str(c).strip() for c in all_columns]
    excluded_set = set(AUDIT_COLUMNS) | {TARGET_COLUMN} | set(CONSTANT_FEATURES) | set(DUPLICATE_FEATURES)
    if exclude_leakage_features:
        excluded_set |= set(LEAKAGE_PRONE_FEATURES)

    model_features = [c for c in cols if c not in excluded_set]
    binary_cols = [c for c in model_features if c in BINARY_FLAG_FEATURES]
    continuous_cols = [c for c in model_features if c not in BINARY_FLAG_FEATURES]
    categorical_cols: List[str] = []

    return {
        "model_features": model_features,
        "continuous_cols": continuous_cols,
        "binary_cols": binary_cols,
        "categorical_cols": categorical_cols,
        "excluded_cols": [c for c in cols if c in excluded_set],
    }


def deduplicate_and_resolve_conflicts(
    df: pd.DataFrame,
    raw_feature_cols: Sequence[str],
    target_col: str = TARGET_COLUMN,
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Remove exact duplicate rows and conflicting-label identical feature vectors.

    1. Drops exact duplicates across all raw feature columns + target label
       (keeps first occurrence, preserving chronological session order).
    2. Identifies feature vectors appearing with >1 distinct label and removes
       those ambiguous rows to prevent cross-split label contradiction leakage.
    """
    initial_rows = len(df)
    dedup_subset = list(raw_feature_cols) + [target_col]
    df_no_exact_dups = df.drop_duplicates(subset=dedup_subset, keep="first").copy()
    exact_dups_removed = initial_rows - len(df_no_exact_dups)

    # Identify conflicting-label feature vectors among remaining unique (X, y) rows
    feat_dup_mask = df_no_exact_dups.duplicated(subset=list(raw_feature_cols), keep=False)
    conflicting_rows_removed = 0
    if feat_dup_mask.any():
        dup_candidates = df_no_exact_dups.loc[feat_dup_mask, list(raw_feature_cols) + [target_col]]
        n_labels_per_vec = dup_candidates.groupby(list(raw_feature_cols), dropna=False)[target_col].transform("nunique")
        conflict_indices = dup_candidates.index[n_labels_per_vec > 1]
        conflicting_rows_removed = len(conflict_indices)
        if conflicting_rows_removed > 0:
            df_clean = df_no_exact_dups.drop(index=conflict_indices).reset_index(drop=True)
        else:
            df_clean = df_no_exact_dups.reset_index(drop=True)
    else:
        df_clean = df_no_exact_dups.reset_index(drop=True)

    stats = {
        "initial_rows": initial_rows,
        "exact_duplicates_removed": exact_dups_removed,
        "conflicting_label_rows_removed": conflicting_rows_removed,
        "final_rows": len(df_clean),
    }
    return df_clean, stats


def split_dataset(
    df: pd.DataFrame,
    feature_cols: Sequence[str],
    target_col: str = TARGET_COLUMN,
    audit_cols: Optional[Sequence[str]] = None,
    train_size: float = TRAIN_RATIO,
    val_size: float = VAL_RATIO,
    test_size: float = TEST_RATIO,
    random_state: int = RANDOM_STATE,
) -> Dict[str, Union[pd.DataFrame, pd.Series]]:
    """Perform a stratified Train / Validation / Test split prior to fitting transformers."""
    if not np.isclose(train_size + val_size + test_size, 1.0):
        raise ValueError("train_size + val_size + test_size must sum to 1.0")

    resolved_audit = [c for c in (audit_cols or AUDIT_COLUMNS) if c in df.columns]
    X = df[list(feature_cols)]
    y = df[target_col]
    audit = df[resolved_audit] if resolved_audit else pd.DataFrame(index=df.index)

    temp_size = val_size + test_size
    idx_all = np.arange(len(df))
    idx_train, idx_temp = train_test_split(
        idx_all,
        test_size=temp_size,
        stratify=y,
        random_state=random_state,
    )

    val_fraction_of_temp = val_size / temp_size
    idx_val, idx_test = train_test_split(
        idx_temp,
        test_size=(1.0 - val_fraction_of_temp),
        stratify=y.iloc[idx_temp],
        random_state=random_state,
    )

    return {
        "X_train": X.iloc[idx_train].reset_index(drop=True),
        "X_val": X.iloc[idx_val].reset_index(drop=True),
        "X_test": X.iloc[idx_test].reset_index(drop=True),
        "y_train": y.iloc[idx_train].reset_index(drop=True),
        "y_val": y.iloc[idx_val].reset_index(drop=True),
        "y_test": y.iloc[idx_test].reset_index(drop=True),
        "audit_train": audit.iloc[idx_train].reset_index(drop=True),
        "audit_val": audit.iloc[idx_val].reset_index(drop=True),
        "audit_test": audit.iloc[idx_test].reset_index(drop=True),
    }


def build_preprocessor(
    continuous_cols: Sequence[str],
    binary_cols: Sequence[str],
    categorical_cols: Optional[Sequence[str]] = None,
    non_negative_cols: Optional[Sequence[str]] = None,
) -> Pipeline:
    """Build an inference-ready Scikit-learn Pipeline wrapping FlowSanitizer and ColumnTransformer.

    Must be fitted strictly on X_train to prevent any data leakage.
    """
    cont_list = list(continuous_cols)
    bin_list = list(binary_cols)
    cat_list = list(categorical_cols) if categorical_cols is not None else []
    all_features = cont_list + bin_list + cat_list
    non_neg = list(non_negative_cols) if non_negative_cols is not None else (cont_list + bin_list)

    continuous_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("log1p", Log1pTransformer()),
            ("scaler", RobustScaler()),
        ]
    )

    binary_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
        ]
    )

    transformers = [
        ("continuous", continuous_pipe, cont_list),
        ("binary_flags", binary_pipe, bin_list),
        ("missing_indicators", MissingIndicator(features="missing-only"), cont_list),
    ]

    if cat_list:
        categorical_pipe = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]
        )
        transformers.append(("categorical", categorical_pipe, cat_list))

    col_transformer = ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        verbose_feature_names_out=True,
    )

    pipeline = Pipeline(
        steps=[
            ("sanitizer", FlowSanitizer(feature_names=all_features, non_negative_cols=non_neg)),
            ("features", col_transformer),
            ("variance_filter", VarianceThreshold(threshold=0.0)),
        ]
    )
    return pipeline


def compute_train_class_weights(
    y_train: Sequence[str],
    label_encoder: LabelEncoder,
) -> Dict[str, float]:
    """Compute balanced inverse-frequency class weights strictly from training labels."""
    y_encoded = label_encoder.transform(y_train)
    classes = np.arange(len(label_encoder.classes_))
    weights = compute_class_weight(class_weight="balanced", classes=classes, y=y_encoded)
    return {
        str(cls_name): round(float(w), 6)
        for cls_name, w in zip(label_encoder.classes_, weights)
    }


def preprocess_inference_batch(
    df_raw: pd.DataFrame,
    preprocessor: Pipeline,
) -> np.ndarray:
    """Transform unseen raw flow DataFrames using the train-fitted preprocessing pipeline."""
    return preprocessor.transform(df_raw)
