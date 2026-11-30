# Network Intrusion Detection and Attack Classification Using Machine Learning

## Project Overview

This project builds a multiclass network-flow classification workflow around the CICIDS2017 dataset. It includes dataset auditing, exploratory analysis, train-only preprocessing, model comparison and tuning, a saved Random Forest inference pipeline, a FastAPI service, and a React dashboard. The API accepts raw flow features and applies the saved preprocessing pipeline before inference.

This is an academic and portfolio project, not a production-grade real-time intrusion detection system.

## Problem Statement

Network intrusion detection helps identify malicious activity among large volumes of benign traffic. Supervised machine learning can learn patterns in labeled flow statistics and classify traffic into known benign and attack categories. Such predictions can support investigation, but they are not a substitute for layered security controls or analyst validation.

## Key Features

- CICIDS2017 dataset processing and data-quality auditing.
- Exploratory data analysis and imbalance analysis.
- Reproducible preprocessing and stratified train/validation/test splits.
- Comparison of multiple supervised algorithms.
- Randomized hyperparameter optimization using training data only.
- Saved Tuned Random Forest classifier and preprocessing artifacts.
- Single network-flow prediction and batch CSV prediction.
- Model confidence and class probabilities for the final Random Forest.
- Interactive dashboard, recent session activity, and analytics.
- FastAPI REST API with raw-feature validation and batch limits.

## System Architecture

```mermaid
flowchart LR
    A[CICIDS2017 CSVs] --> B[Data cleaning and label normalization]
    B --> C[EDA and quality audit]
    C --> D[Train / validation / test split]
    D --> E[Train-fitted preprocessing]
    E --> F[Model training and comparison]
    F --> G[Hyperparameter tuning]
    G --> H[Final Tuned Random Forest]
    E --> I[Saved preprocessor and label encoder]
    H --> J[FastAPI backend]
    I --> J
    K[React + TypeScript frontend] -->|65 raw flow features| J
    J -->|class, confidence, probabilities| K
```

The training pipeline uses processed matrices. At inference, the API receives **65 raw features**, applies the saved preprocessing pipeline once to produce **74 transformed `float32` features**, and decodes predictions using the saved label encoder.

## Technology Stack

| Area | Technologies used |
|---|---|
| Data and modeling | Python, Pandas, NumPy, scikit-learn, Joblib, PyArrow |
| API | FastAPI, Pydantic, Uvicorn |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Charts and browser API | Recharts, Axios, Papa Parse, Lucide React |
| Tests and analysis | pytest, Jupyter notebooks, Matplotlib, Seaborn |

XGBoost was an optional Phase 5 candidate but was not trained because the `xgboost` package was unavailable. The final model is a scikit-learn Random Forest.

## Dataset Information

- **Dataset:** CICIDS2017 `MachineLearningCVE` flow CSV release.
- **Dataset source:** [Canadian Institute for Cybersecurity CICIDS2017 page](https://www.unb.ca/cic/datasets/ids-2017.html). The source page requests citation of Iman Sharafaldin, Arash Habibi Lashkari, and Ali A. Ghorbani, “Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,” ICISSP, January 2018.
- **Observed original data:** 8 CSV files, 2,830,743 rows, and 79 columns (78 numeric flow fields plus `Label`).
- **Project classes:** 15 traffic classes: `BENIGN`, `Bot`, `DDoS`, `DoS GoldenEye`, `DoS Hulk`, `DoS Slowhttptest`, `DoS slowloris`, `FTP-Patator`, `Heartbleed`, `Infiltration`, `PortScan`, `SSH-Patator`, `Web Attack - Brute Force`, `Web Attack - Sql Injection`, and `Web Attack - XSS`.
- **Model input contract:** 65 selected raw numeric features; target and unsuitable/leakage-prone columns are not request features.
- **Model feature contract:** 74 transformed features, comprising continuous features, binary flags, and missingness indicators.
- **Preprocessing:** label/header normalization, duplicate/conflict handling, stratified 70/15/15 split, and a preprocessing pipeline fitted on training data only. See [Dataset](docs/DATASET_REPORT.md), [EDA](docs/EDA_REPORT.md), [Preprocessing](docs/PREPROCESSING_REPORT.md), and [Split](docs/DATA_SPLIT_REPORT.md) reports for details.

Raw source CSVs and processed Parquet matrices are not included in ordinary Git because of their size. They are left untouched on this machine. See [GitHub distribution notes](#github-and-large-files).

## Model Performance

The six Phase 5 candidates were evaluated on the validation split. KNN and LinearSVC used reproducible training subsets; XGBoost was not trained. The tuned Random Forest was selected by validation macro F1 and evaluated once on the held-out test split after selection.

| Candidate | Training rows | Validation accuracy | Validation macro F1 |
|---|---:|---:|---:|
| Logistic Regression | 1,764,676 | 0.830364 | 0.392448 |
| Decision Tree | 1,764,676 | 0.954073 | 0.636504 |
| Random Forest baseline | 1,764,676 | 0.962856 | 0.661108 |
| K-Nearest Neighbors | 20,000 | 0.993537 | 0.658291 |
| LinearSVC | 150,000 | 0.978733 | 0.559123 |
| XGBoost | Not trained | — | — |
| **Tuned Random Forest (selected)** | **1,764,676** | **0.965225** | **0.670344** |

**Final held-out test results for the selected Tuned Random Forest:**

- Accuracy: **0.964744**
- Macro F1: **0.666618**
- Macro precision: **0.647074**
- Macro recall: **0.885701**
- Weighted F1: **0.979031**

Values above are transcribed from the existing Phase 5–7 reports and final model report without rounding beyond the published precision. The severe class imbalance makes accuracy and weighted F1 appear substantially stronger than macro F1. Rare classes have very small test supports; the random row split can retain capture-session and temporal similarity across splits. These results do not establish production generalization. See [Model Training](docs/MODEL_TRAINING_REPORT.md), [Model Evaluation](docs/MODEL_EVALUATION_REPORT.md), [Hyperparameter Tuning](docs/HYPERPARAMETER_TUNING_REPORT.md), and [Final Model](docs/FINAL_MODEL_REPORT.md).

## Installation and Setup (Windows PowerShell)

Run these commands from the project root. The Python requirements file is pinned for the backend and its tests.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
npm ci --prefix frontend
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

If PowerShell blocks activation, for this terminal only:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

The backend requires these local files: `artifacts/final/final_model.joblib`, `artifacts/final/model_metadata.json`, `dataset/processed/artifacts/feature_metadata.json`, `dataset/processed/artifacts/preprocessor.joblib`, and `dataset/processed/artifacts/label_encoder.joblib`. The processed train/validation/test Parquet matrices are not needed to serve predictions.

The existing requirements file is backend-focused. Notebook execution additionally depends on notebook tooling and analysis packages; the repository does not currently have a separate, locked ML/notebook requirements file.

The inference bundle is included in the repository as ordinary Git files (each file is below GitHub's 100 MB per-file limit): `artifacts/final/final_model.joblib`, `artifacts/final/model_metadata.json`, `dataset/processed/artifacts/feature_metadata.json`, `dataset/processed/artifacts/preprocessor.joblib`, and `dataset/processed/artifacts/label_encoder.joblib`. No Git LFS setup or separate model download is required for inference.

### Start the backend

In a PowerShell terminal with the virtual environment activated:

```powershell
Set-Location .\backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

The interactive API docs are at `http://127.0.0.1:8001/docs`.

### Start the frontend

In a second terminal:

```powershell
Set-Location .\frontend
npm run dev
```

Open the Vite URL, normally `http://localhost:5173`. The default frontend API URL is `http://localhost:8001`; configure it with `VITE_API_BASE_URL` in `frontend/.env` if the backend uses another address.

### Environment configuration

- Backend: copy `backend/.env.example` to `backend/.env`. Artifact locations, `MAX_BATCH_SIZE` (default 256), and `CORS_ORIGINS` are configurable there. No credentials are required.
- Frontend: copy `frontend/.env.example` to `frontend/.env`. `VITE_API_BASE_URL` and `VITE_MAX_BATCH_SIZE` are supported. Do not put secrets in `VITE_` variables because they are exposed to the browser.

## API Documentation

The backend exposes:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | API and model loading status |
| `GET` | `/api/v1/metadata` | Ordered raw/transformed features, labels, and inference capabilities |
| `POST` | `/api/v1/predict` | Predict one flow from exactly 65 finite raw numeric features |
| `POST` | `/api/v1/predict/batch` | Predict multiple flows; default maximum is 256 |

The single request schema is `{"features": {"<raw feature name>": <finite number>, ...}}`. For an executable request with all 65 actual feature names and values, use [`backend/sample_request.json`](backend/sample_request.json). Example:

```powershell
$payload = Get-Content .\backend\sample_request.json -Raw
Invoke-RestMethod -Uri http://127.0.0.1:8001/api/v1/predict `
  -Method Post -ContentType "application/json" -Body $payload
```

The actual saved sample response has this schema:

```json
{
  "predicted_class": "BENIGN",
  "predicted_class_id": 0,
  "confidence": 1.0,
  "probabilities": {
    "BENIGN": 1.0,
    "Bot": 0.0,
    "DDoS": 0.0,
    "DoS GoldenEye": 0.0,
    "DoS Hulk": 0.0,
    "DoS Slowhttptest": 0.0,
    "DoS slowloris": 0.0,
    "FTP-Patator": 0.0,
    "Heartbleed": 0.0,
    "Infiltration": 0.0,
    "PortScan": 0.0,
    "SSH-Patator": 0.0,
    "Web Attack - Brute Force": 0.0,
    "Web Attack - Sql Injection": 0.0,
    "Web Attack - XSS": 0.0
  },
  "model_name": "Tuned Random Forest"
}
```

Batch requests wrap the same complete single-flow schema in `{"flows": [...]}`; responses contain `count` and a `predictions` array. The backend returns 422 for invalid schema/value inputs, 413 for a batch over the configured limit, and 503 when model loading or inference is unavailable. The API never accepts the 74 transformed columns from clients.

## Frontend Features

The React application has six pages:

1. **Dashboard** — current-session counts, attack distribution, recent predictions, and navigation actions.
2. **Single Prediction** — metadata-driven raw feature entry, verified sample loading, and class/probability results.
3. **Batch Prediction** — CSV validation, preview, batched API calls, result filtering/sorting, and CSV export.
4. **Analytics** — charts and metrics calculated from predictions made in the current browser session.
5. **API Status** — backend health, model state, feature schemas, classes, and probability/preprocessing capability.
6. **About** — project and system information.

Dashboard and analytics are session-scoped, not live network monitoring or dataset-wide performance dashboards.

## Testing

From the backend directory:

```powershell
python -m pytest tests -v
```

From the frontend directory:

```powershell
npm run build
npm run lint
```

The latest recorded backend suite result is **29 passed, 0 failed, 0 skipped**. Frontend build and lint checks were recorded as passing; `npm run lint` invokes Oxlint (ESLint is not configured). See [Backend Verification](docs/BACKEND_VERIFICATION_REPORT.md) and [Final Project Verification](docs/FINAL_PROJECT_VERIFICATION_REPORT.md) for scopes and limitations. Re-run these commands on the clone before relying on them.

## Project Structure

```text
.
├── artifacts/
│   ├── evaluation/       # validation outputs, tuning records, figures
│   ├── experiments/      # baseline models and training comparisons
│   └── final/            # selected model, metadata, test metrics
├── backend/
│   ├── app/              # FastAPI app, model loading, routes, schemas
│   ├── tests/            # API, runtime, and inference tests
│   └── requirements.txt
├── dataset/
│   ├── raw/              # local CICIDS2017 source CSVs (excluded from Git)
│   ├── processed/        # small inference artifacts; Parquet matrices excluded
│   └── testing/          # small 100-row DDoS CSV for batch demonstrations
├── docs/                 # phase reports, verification, demo, interview guide
├── frontend/
│   ├── public/           # sample requests and real training examples
│   └── src/              # React pages, components, services, session state
├── notebooks/            # Phases 1–7 analysis and modeling notebooks
├── reports/figures/      # generated analysis figures
├── scripts/              # reusable dataset helper scripts
├── src/                  # reusable data and model-training modules
├── .gitignore
└── README.md
```

## Limitations and Future Improvements

- Verification is local. No production deployment or deployment verification has been performed.
- No production load, concurrency, or sustained-throughput testing has been performed.
- CICIDS2017 is a highly imbalanced, controlled-lab dataset from 2017. Its attack classes are tied to capture sessions; the current stratified random split can leave session/capture similarity across train, validation, and test.
- Some classes have only one to six held-out test examples, so per-class metrics for these classes are unstable.
- The project has no live packet capture, inline blocking, alert persistence, authentication, or historical database.
- XGBoost was not trained because it was not installed. LinearSVC was used as the computationally practical SVM implementation and does not provide probabilities.
- Production improvements would include a session/group-aware evaluation where feasible, broader contemporary datasets, calibration/threshold analysis, load and security testing, deployment hardening, monitoring, and model/data versioning.
- Notebook/training dependencies are not captured in a dedicated locked requirements file.

## Author and License

- **Author:** Not specified. Add the correct author or project-team attribution before publication.
- **License:** Not declared. Choose and add a license only after confirming the dataset, code, and artifact distribution terms.

## GitHub and Large Files

The root `.gitignore` excludes runtime caches, local environments, `.env` files, frontend build/dependencies, raw CSVs, processed Parquet matrices, and a redundant nested project copy. It does not delete or alter those files. Current local inventory: raw data **843.66 MiB**, processed data **284.70 MiB**, and the nested duplicate copy **1,371.04 MiB**. These large data files are not tracked. Small real-data fixtures are included with the project owner's confirmation of redistribution permission and the dataset citation above. The final model is approximately **20.82 MiB** and its required inference metadata/preprocessor artifacts are tracked alongside it.
