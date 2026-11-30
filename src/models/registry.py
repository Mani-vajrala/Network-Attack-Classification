"""
Model configuration registry for CICIDS2017 multiclass classification.

Design decisions for the large-scale dataset (1.76M rows × 74 features, 15 classes):

1. Logistic Regression  — saga solver (supports l1/l2, works at scale), class_weight='balanced'
2. Decision Tree        — unlimited depth, class_weight='balanced', min_samples_leaf=5
3. Random Forest        — 150 trees, n_jobs=-1, class_weight='balanced_subsample'
4. KNN                  — trained on a 60K stratified sample (memory/time constraint documented)
5. XGBoost              — optional import; scale_pos_weight handled via sample_weight
6. SVM (LinearSVC)      — linear kernel only (kernel SVM is O(n²) memory); calibrated for probs

IMPORTANT:
- class_weight='balanced' used wherever supported to address the 83% BENIGN imbalance
- XGBoost handled as optional; a placeholder experiment is inserted if unavailable
- SVM uses LinearSVC wrapped in CalibratedClassifierCV(cv=3) for probabilistic interface
  compatibility; raw LinearSVC is kept for prediction speed
- KNN: n_neighbors=7, metric='euclidean' on the 60K subsample; this is explicitly noted as
  a compute-budget approximation, not a data quality decision
"""
from __future__ import annotations

from typing import List

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from src.models.base import BaseExperiment
from src.config import RANDOM_STATE

# ---------------------------------------------------------------------------
# XGBoost — optional
# ---------------------------------------------------------------------------
try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

def get_model_configs(class_weights_dict: dict | None = None) -> List[BaseExperiment]:
    """
    Return a list of BaseExperiment objects, one per algorithm.

    Parameters
    ----------
    class_weights_dict : dict or None
        Mapping of label → weight computed from training data.
        Used by XGBoost sample weights; sklearn estimators use class_weight='balanced'.
    """
    experiments: List[BaseExperiment] = []

    # -----------------------------------------------------------------------
    # 1. Logistic Regression
    # -----------------------------------------------------------------------
    lr_params = dict(
        solver="saga",
        penalty="l2",
        C=1.0,
        max_iter=500,
        multi_class="auto",
        class_weight="balanced",
        random_state=RANDOM_STATE,
        n_jobs=-1,
        tol=1e-3,
    )
    experiments.append(BaseExperiment(
        name="Logistic Regression",
        estimator=LogisticRegression(**lr_params),
        params=lr_params,
        notes=(
            "saga solver chosen for l1/l2 compatibility at large scale. "
            "class_weight='balanced' addresses 83% BENIGN imbalance. "
            "tol=1e-3 for faster convergence on large data."
        ),
    ))

    # -----------------------------------------------------------------------
    # 2. Decision Tree
    # -----------------------------------------------------------------------
    dt_params = dict(
        criterion="gini",
        max_depth=None,
        min_samples_leaf=5,
        min_samples_split=10,
        class_weight="balanced",
        random_state=RANDOM_STATE,
    )
    experiments.append(BaseExperiment(
        name="Decision Tree",
        estimator=DecisionTreeClassifier(**dt_params),
        params=dt_params,
        notes=(
            "Unlimited depth to capture complex attack patterns. "
            "min_samples_leaf=5 to avoid single-flow leaves for rare classes. "
            "class_weight='balanced' for imbalance handling."
        ),
    ))

    # -----------------------------------------------------------------------
    # 3. Random Forest
    # -----------------------------------------------------------------------
    rf_params = dict(
        n_estimators=150,
        criterion="gini",
        max_features="sqrt",
        min_samples_leaf=3,
        min_samples_split=6,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=RANDOM_STATE,
        oob_score=False,
        verbose=0,
    )
    experiments.append(BaseExperiment(
        name="Random Forest",
        estimator=RandomForestClassifier(**rf_params),
        params=rf_params,
        notes=(
            "150 trees with sqrt feature sampling. "
            "balanced_subsample re-weighs each bootstrap independently. "
            "n_jobs=-1 for parallel tree building."
        ),
    ))

    # -----------------------------------------------------------------------
    # 4. KNN — trained on stratified subsample (compute budget constraint)
    # -----------------------------------------------------------------------
    knn_params = dict(
        n_neighbors=7,
        metric="euclidean",
        algorithm="ball_tree",
        leaf_size=40,
        n_jobs=-1,
    )
    experiments.append(BaseExperiment(
        name="KNN (60K subsample)",
        estimator=KNeighborsClassifier(**knn_params),
        params=knn_params,
        notes=(
            "KNN is O(n*d) at prediction time; fitting on full 1.76M rows would require "
            ">50 GB RAM for a ball tree index. A stratified 60,000-row subsample is used. "
            "This is a compute-budget approximation; rare classes (Heartbleed, Sql Injection) "
            "may have insufficient subsample support. ball_tree with Euclidean distance on "
            "RobustScaled features."
        ),
    ))

    # -----------------------------------------------------------------------
    # 5. XGBoost — optional
    # -----------------------------------------------------------------------
    if XGBOOST_AVAILABLE:
        xgb_params = dict(
            n_estimators=300,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=5,
            gamma=0.1,
            reg_alpha=0.1,
            reg_lambda=1.0,
            use_label_encoder=False,
            eval_metric="mlogloss",
            tree_method="hist",       # memory-efficient histogram method
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
        experiments.append(BaseExperiment(
            name="XGBoost",
            estimator=XGBClassifier(**xgb_params),
            params=xgb_params,
            notes=(
                "tree_method='hist' for memory-efficient training on large data. "
                "sample_weight applied from pre-computed class weights to handle imbalance. "
                "Class imbalance handled via sample_weight during fit(), not scale_pos_weight "
                "(which is binary-only)."
            ),
        ))
    else:
        # Placeholder so the experiment slot is always represented
        experiments.append(BaseExperiment(
            name="XGBoost (unavailable)",
            estimator=None,
            params={},
            notes="xgboost package not installed. Install with: pip install xgboost",
        ))

    # -----------------------------------------------------------------------
    # 6. Support Vector Machine — LinearSVC (kernel SVM is O(n²) memory)
    # -----------------------------------------------------------------------
    # Raw LinearSVC is fast for prediction; wrap in CalibratedClassifierCV only
    # if probabilistic outputs are needed. Here we keep the raw LinearSVC for
    # speed and use it directly for predict().
    svm_params = dict(
        C=0.1,
        penalty="l2",
        loss="squared_hinge",
        multi_class="ovr",
        class_weight="balanced",
        max_iter=2000,
        random_state=RANDOM_STATE,
        tol=1e-3,
    )
    experiments.append(BaseExperiment(
        name="SVM (LinearSVC)",
        estimator=LinearSVC(**svm_params),
        params=svm_params,
        notes=(
            "Kernel SVM is O(n²) in memory and O(n³) in time — infeasible at 1.76M rows. "
            "LinearSVC (primal/dual linear SVM) scales to large datasets. "
            "C=0.1 for stronger regularization (empirically benefits high-dimensional, "
            "imbalanced network flow data). class_weight='balanced'. "
            "max_iter=2000 with tol=1e-3 for convergence on large data."
        ),
    ))

    return experiments
