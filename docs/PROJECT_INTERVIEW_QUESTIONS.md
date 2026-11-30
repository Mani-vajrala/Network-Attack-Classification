# Project Interview Questions and Answers

Answers reflect this repository's implementation and recorded reports. They distinguish validation/test metrics from individual demo predictions.

## 1. Cybersecurity and intrusion detection

### 1. What does a network intrusion detection system do?

It analyzes network activity for signs of malicious behavior and raises information for investigation. This project classifies flow-level records; it does not capture live packets, block traffic, or replace a production IDS.

### 2. What is a network flow, and why classify flows?

A flow summarizes traffic between endpoints over time using statistics such as duration, packet counts, byte counts, packet lengths, and inter-arrival times. Flow features are more compact than packet payloads and are the representation used by the CICIDS2017 MachineLearningCVE dataset in this project.

### 3. Is a model prediction proof that traffic is malicious?

No. It is a model output learned from labeled examples. Confidence is the model's maximum predicted class probability, not a guarantee or necessarily a calibrated probability of real-world risk. Operational decisions need validation, context, and additional controls.

## 2. CICIDS2017 dataset

### 4. Why use CICIDS2017?

It provides labeled network-flow examples spanning benign traffic and multiple attack types, making it suitable for a supervised multiclass project. Its limitations—age, lab setup, class imbalance, and capture-specific patterns—are explicitly documented.

### 5. How many records and classes were used?

The raw source audit reports 2,830,743 rows across eight CSV files. Deduplication and conflicting-label resolution leave 2,520,966 rows for splitting. The project retains 15 classes.

### 6. What are important dataset limitations?

The dataset is from a controlled 2017 environment, highly imbalanced, and contains capture artifacts. Several classes have very few examples. Attack classes are associated with particular capture sessions, and a row-random split cannot demonstrate generalization to entirely new networks or periods.

## 3. Data preprocessing

### 7. Why does the API accept 65 features while the model uses 74?

The API accepts 65 raw selected CICIDS2017 flow features. The saved preprocessor transforms them into 74 model columns: 55 continuous outputs, 10 binary flags, and 9 missingness indicators. The extra columns encode preprocessing-derived representations, not additional client-supplied values.

### 8. What preprocessing is applied?

The saved pipeline sanitizes invalid flow values, imputes continuous and flag fields, applies `log1p` and `RobustScaler` to continuous features, creates missingness indicators, and retains the model's recorded feature order. It is loaded from disk and applied by the API to raw requests.

### 9. How did you avoid preprocessing leakage?

The data was split before fitting statistical preprocessing. The imputer, scaler, feature selection, and label encoder were fitted on training data only, then reused for validation/test transformations and inference. Model selection did not use the test split.

## 4. Supervised learning

### 10. What makes this supervised learning?

Each training flow has a known `Label`. The algorithms learn a mapping from numeric flow features to one of the 15 labels, then produce predicted labels for unseen feature rows.

### 11. Which algorithms were compared?

Logistic Regression, Decision Tree, Random Forest, K-Nearest Neighbors, LinearSVC as the practical linear SVM implementation, and an optional XGBoost configuration. XGBoost was not trained because the package was unavailable.

### 12. Why use class weighting?

BENIGN dominates the data while several attack classes are rare. Class weights penalize errors on underrepresented classes more heavily during training. This helps address imbalance but does not create missing information or make tiny classes statistically reliable.

## 5. Random Forest

### 13. Why did you choose Random Forest?

The tuned Random Forest had the highest recorded validation macro F1 among the selected candidate comparison: 0.670344, compared with 0.661108 for the baseline Random Forest. It handles nonlinear feature interactions, supports multiclass probabilities, and is the saved final estimator. Selection was based on validation performance, not test results.

### 14. What final Random Forest configuration was selected?

The recorded configuration uses 40 trees, maximum depth 24, `max_features=0.5`, `min_samples_leaf=5`, `min_samples_split=20`, `class_weight="balanced_subsample"`, `n_jobs=2`, and `random_state=42`.

### 15. What is a limitation of impurity-based feature importance?

It describes how the fitted trees used features to reduce impurity, not causal influence. Correlated features can share or distort importance, and dataset shortcuts can rank highly. The project reports feature importance as descriptive rather than causal evidence.

## 6. Hyperparameter tuning

### 16. How was tuning performed?

Six randomized parameter candidates were compared using three-fold stratified cross-validation on a fixed-seed 50,000-row subset of training data. Macro F1 was the search score. The selected configuration was refit on the full 1,764,676-row training split.

### 17. Was the test set used to select the model?

No. Training-only cross-validation chose the configuration; validation compared baseline and tuned candidates. The final model was persisted before the test split was loaded and was evaluated on the test split once afterward.

### 18. Why did you not tune every possible model exhaustively?

The dataset is large and tuning is computationally expensive. A bounded randomized search of six configurations on a stratified subset provided a practical selection process. It is not exhaustive and may miss better configurations; the report records this limitation.

## 7. Evaluation metrics

### 19. Why is macro F1 important here?

Macro F1 computes F1 for each class and gives each class equal weight. It exposes poor minority-class performance that can be hidden when aggregate metrics are dominated by BENIGN.

### 20. Why are accuracy and macro F1 different?

On the held-out test set, accuracy is 0.964744 while macro F1 is 0.666618. The test data is imbalanced, so a model can classify the majority class very well while still performing poorly on rare attack classes. The tuned model's test results show this gap directly.

### 21. What were the final test metrics?

For the selected Tuned Random Forest: accuracy **0.964744**, macro precision **0.647074**, macro recall **0.885701**, macro F1 **0.666618**, and weighted F1 **0.979031**. The report's per-class supports show only one Heartbleed example and three Web Attack - Sql Injection examples, so those class estimates are unstable.

## 8. FastAPI and backend architecture

### 22. How does the API apply preprocessing?

Clients send exactly 65 raw features. Pydantic and prediction validation reject missing/extra features and invalid or non-finite numbers. The backend applies the saved preprocessor once, producing the recorded ordered 74-feature `float32` matrix, predicts, and decodes the class ID with the saved label encoder.

### 23. When are model artifacts loaded?

The FastAPI application lifespan loads the model bundle—estimator, preprocessor, encoder, and metadata—once at startup. Request handlers reuse it; they do not reload or retrain the model for each prediction.

### 24. How does batch prediction work?

The request contains a list of single-flow objects. The backend checks the configured maximum (default 256), preprocesses the flows together, predicts them in the submitted order, and returns a prediction array and count. The frontend submits CSV data in bounded chunks and maps responses back to input rows.

## 9. React frontend

### 25. How does the frontend know the required feature names?

It requests `/api/v1/metadata` and builds the single-flow form and CSV header validation from the returned ordered 65 raw feature names. This avoids maintaining a second manually typed feature schema.

### 26. What happens when a sample is loaded?

The sample dropdown selects a packaged real training example. The frontend checks its feature names against metadata and populates the 65 raw input fields. The sample's original label is kept out of the API feature payload.

### 27. Are dashboard counts historical or live network statistics?

Neither. They are calculated from prediction records held in the current browser session. There is no database, long-term history, or packet-capture feed.

## 10. Engineering decisions and limitations

### 28. What are the limitations of the train/test split?

The split is stratified and random by row because the dataset's attack classes are confined to particular sessions, making a strict leave-session-out split unable to cover all classes. Exact duplicates and conflicting labels were addressed before splitting, but temporal/capture similarity and distinct identical feature vectors can still cross split boundaries. Test metrics may therefore be optimistic for new environments.

### 29. Why use 20,000 training rows for KNN and 150,000 for LinearSVC?

Full KNN training/prediction at roughly 1.76 million rows has high memory and distance-computation cost. Kernel SVM training is also impractical at that size. The project used reproducible stratified subsets and evaluated on the full validation set; LinearSVC is a linear one-vs-rest SVM and does not provide `predict_proba()`.

### 30. What would you change before production use?

Evaluate on newer independent datasets and traffic, investigate group/time-aware splitting, measure calibration and operational thresholds, perform sustained-load and security testing, harden deployment and secrets management, add monitoring/versioning and an alert workflow, and validate the model with domain experts. The current project has no live packet capture or production deployment verification.
