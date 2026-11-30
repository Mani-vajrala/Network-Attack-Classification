# Five-Minute Project Demonstration Guide

## Before the demonstration

From the project root, ensure the final model and preprocessing artifacts are present. The original raw CICIDS2017 CSVs are not required to run the API or UI demo.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
npm ci --prefix frontend
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

The copy commands are only needed if the local `.env` files do not already exist. Keep them private and do not commit them.

## Start the application

**Terminal 1 — backend**, from the repository root after activating `.venv`:

```powershell
Set-Location .\backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Optional API check in another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

**Terminal 2 — frontend:**

```powershell
Set-Location .\frontend
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). Swagger UI is at `http://127.0.0.1:8001/docs`.

## Timed walkthrough and suggested speaking script

### 0:00–0:35 — Problem

**Show:** Dashboard.

**Say:** “Network intrusion detection is a classification problem over network flows: the system must distinguish benign traffic from known attack categories. This project demonstrates a supervised-learning pipeline and inference interface; it does not capture packets or block traffic.”

### 0:35–1:10 — Dataset

**Show:** Dataset report or explain from the dashboard context.

**Say:** “The project used the CICIDS2017 MachineLearningCVE flow CSVs. The audited source contains about 2.83 million rows, 78 numeric flow fields, and a label. After duplicate/conflicting-label handling and feature exclusions, the model workflow uses 15 classes and 65 raw request features. The data is strongly imbalanced and comes from a controlled 2017 lab.”

The original dataset's official download URL is not recorded in the existing project documents; do not present an unverified URL as the source.

### 1:10–1:55 — Pipeline and model choice

**Show:** [`docs/MODEL_TRAINING_REPORT.md`](MODEL_TRAINING_REPORT.md), then [`docs/FINAL_MODEL_REPORT.md`](FINAL_MODEL_REPORT.md).

**Say:** “We split the cleaned data into stratified train, validation, and test sets. The preprocessing pipeline was fit on training data only. It maps the 65 raw features to 74 transformed `float32` features. We compared Logistic Regression, Decision Tree, Random Forest, KNN, and a practical linear SVM; XGBoost was skipped because its optional dependency was not installed. Hyperparameter selection used training-only cross-validation and validation macro F1. The selected Tuned Random Forest achieved validation macro F1 0.670344 and held-out test accuracy 0.964744 with macro F1 0.666618.”

### 1:55–2:20 — Backend

**Show:** Swagger UI or API Status page.

**Say:** “At startup FastAPI loads the saved model, preprocessor, label encoder, and metadata once. The request contract is raw features. The API validates the exact feature names and finite numeric values, preprocesses once, and returns a decoded class and model probabilities.”

Point out `GET /health`, `GET /api/v1/metadata`, and the two prediction routes in Swagger.

### 2:20–3:20 — Single benign and attack predictions

**Show:** Single Prediction page.

1. Select **BENIGN**, click **Load Sample**, then **Predict**.
2. Select **DDoS** (or another available attack sample), click **Load Sample**, then **Predict**.

**Say:** “These sample inputs are real training-split records packaged with the project, not invented feature values. Loading a sample fills all 65 raw fields. The displayed prediction is the model response; the sample's original label is not being sent as a feature.”

Report the live prediction actually displayed. A training sample prediction demonstrates wiring and is not an evaluation result.

### 3:20–4:15 — Batch prediction

**Show:** Batch Prediction page.

1. Upload `dataset/testing/ddos_batch_test.csv`.
2. Review the parsed input and run prediction.
3. Confirm that the response count matches the 100 CSV rows and inspect the first few rows.

**Say:** “This demonstration CSV contains 100 real rows from the original Friday-afternoon DDoS capture, with exactly the 65 API input columns. Batch responses are associated with input row order. These per-row labels are model outputs and should not be confused with test-set metrics.”

### 4:15–4:40 — Dashboard and analytics

**Show:** Dashboard and Analytics.

**Say:** “These counts, class distribution, and recent activity reflect only predictions made in this browser session. They are not live packet monitoring, historical database records, or dataset-wide performance statistics.”

### 4:40–5:00 — Limitations

**Say:** “The test split is a stratified random row split. Although exact duplicates and conflicting-label rows were addressed, related capture-session patterns can still cross splits, and very rare classes have only a few test examples. There has been no production load test or deployment verification. A next step would be evaluation on newer, independently collected data and deployment hardening.”

## If something fails

- Check backend health at `http://127.0.0.1:8001/health`.
- Confirm `.env` uses the documented defaults and that the final model, preprocessor, label encoder, and metadata artifacts exist.
- The frontend defaults to `http://localhost:8001`; set `VITE_API_BASE_URL` before starting Vite if using another backend URL.
- For the exact request/response contract and common 422/413/503 errors, see [`backend/README.md`](../backend/README.md).

## Presenter notes

- Do not claim production readiness, live network capture, or guaranteed attack detection.
- Do not extrapolate rare-class metrics from one or a few examples.
- Distinguish a sample prediction from held-out test evaluation.
- Add confirmed author and license details before public release; neither is currently specified.
