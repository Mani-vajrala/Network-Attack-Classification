# Network Intrusion Detection API

FastAPI service for the persisted tuned Random Forest classifier. During application lifespan startup, the service loads the saved estimator, fitted preprocessor, label encoder, and metadata once. It does not retrain the model or modify ML artifacts.

## Input and preprocessing contract

The final estimator accepts **74 transformed `float32` features**. The saved fitted preprocessor accepts **65 raw CICIDS2017 flow features** and transforms them into the exact model feature order. The API accepts exactly those 65 raw features and applies the saved preprocessor once. Clients must not send pre-transformed features.

`GET /api/v1/metadata` provides the ordered `request_feature_names` and `expected_feature_names`, input and model feature counts, model input dtype, supported classes and label mapping, probability support, and whether API-side preprocessing is applied.

## Project structure

```text
backend/
  app/
    main.py
    config.py
    model_loader.py
    predictor.py
    schemas.py
    routes/
      health.py
      metadata.py
      prediction.py
  tests/
    fixtures/
      training_attack_samples.json
    test_health.py
    test_metadata.py
    test_prediction.py
    test_runtime.py
  sample_request.json
  requirements.txt
```

Artifacts are loaded only from configured local paths. The API does not accept uploads, choose arbitrary model files, fit preprocessing, or retrain the model.

## Installation

Run commands from the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

The final model and preprocessing artifacts must exist at their configured paths. The requirements are pinned to the versions used for verification.

## Configuration

Copy `backend/.env.example` to `backend/.env` and adjust as needed:

| Variable | Default | Description |
|---|---|---|
| `PROJECT_ROOT` | Repository root | Root used to resolve relative artifact paths; a relative value is resolved from `backend/`. |
| `MODEL_PATH` | `artifacts/final/final_model.joblib` | Selected final estimator. |
| `MODEL_METADATA_PATH` | `artifacts/final/model_metadata.json` | Saved model feature/label metadata. |
| `FEATURE_METADATA_PATH` | `dataset/processed/artifacts/feature_metadata.json` | Transformed feature schema. |
| `PREPROCESSOR_PATH` | `dataset/processed/artifacts/preprocessor.joblib` | Fitted raw-to-transformed pipeline. |
| `LABEL_ENCODER_PATH` | `dataset/processed/artifacts/label_encoder.joblib` | Persisted class-to-ID mapping. |
| `MAX_BATCH_SIZE` | `256` | Maximum flows accepted in one batch request. |
| `CORS_ORIGINS` | Localhost ports 3000/5173 | Comma-separated allowed browser origins. |

Relative artifact paths resolve from `PROJECT_ROOT`. No secrets are required.

## Start the server

From the repository root:

```powershell
Set-Location backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Interactive API documentation is available at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs), and the OpenAPI schema is at `/openapi.json`. Port 8001 matches the frontend's default `VITE_API_BASE_URL`. For local network access, set `--host 0.0.0.0` only when appropriate for your environment.

If artifacts are unavailable or invalid, startup logs the failure and the service remains available in a degraded state: `/health` reports the model as unavailable, while inference and metadata endpoints return HTTP 503. It never falls back to another model.

## Endpoints

### `GET /health`

Returns API status, model loading status, model name, and optional version. A successful load returns `status: "ok"` and `model_loading_status: "loaded"`. The saved metadata currently has no model version, so `model_version` is `null`.

### `GET /api/v1/metadata`

Returns:

- The exact 65 raw request feature names and the 74 transformed model feature names, both in order.
- Supported attack classes and their persisted label IDs.
- Model input dtype, probability support, and API preprocessing status.

### `POST /api/v1/predict`

Predicts one flow. `features` must contain exactly the 65 raw names from `request_feature_names`. Values must be finite JSON numbers (not strings or `null`).

The complete [sample_request.json](./sample_request.json) is a real finite raw CICIDS2017 training-split record; it contains exactly the API's 65 raw feature names and excludes `Label`. Send it from PowerShell while in `backend/`:

```powershell
$payload = Get-Content .\sample_request.json -Raw
Invoke-RestMethod -Uri http://127.0.0.1:8001/api/v1/predict `
  -Method Post -ContentType "application/json" -Body $payload
```

Actual response for that sample:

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

The class ID comes from the saved label encoder. Confidence is the maximum model probability; the API does not fabricate confidence for estimators without probability support.

### `POST /api/v1/predict/batch`

Accepts `{"flows": [{"features": {...}}, ...]}` and returns one prediction per flow plus the count. The default maximum is `256`, configurable through `MAX_BATCH_SIZE`. Empty batches receive HTTP 422; oversized batches receive HTTP 413.

```powershell
$flow = Get-Content .\sample_request.json -Raw | ConvertFrom-Json
$body = @{ flows = @($flow, $flow) } | ConvertTo-Json -Depth 10
Invoke-RestMethod -Uri http://127.0.0.1:8001/api/v1/predict/batch `
  -Method Post -ContentType "application/json" -Body $body
```

## Validation errors and troubleshooting

- **422 Unprocessable Entity**: malformed or empty request, missing/extra features, wrong feature count, non-numeric or `null` values, NaN, or infinity. Feature-schema errors list missing and extra names. Pydantic errors omit rejected values.
- **413 Payload Too Large**: number of batch flows exceeds `MAX_BATCH_SIZE`.
- **503 Service Unavailable**: the model bundle failed startup loading or inference failed. Internal details are logged; local paths and stack traces are not returned in API responses.
- **Degraded health**: verify that the configured model, model metadata, feature metadata, preprocessor, and label encoder exist and belong to the same experiment.
- **Unexpected predictions**: provide raw CICIDS2017 features using the documented feature names and units. Do not send the 74 transformed model columns; the API preprocesses once.

## Tests

From the backend directory:

```powershell
python -m pytest tests -v
```

Integration tests load the saved model and use real training-split examples. Tests cover endpoint responses, the raw/transformed schemas, single/batch consistency, input validation, unavailable and corrupt artifacts, one-time lifespan loading, float32 inference inputs, and local frontend CORS.

## Model artifacts and scope

The configured final estimator, its metadata, the fitted preprocessor, feature metadata, and label encoder must all exist and agree. Missing or inconsistent artifacts do not trigger fallback. This backend has been verified locally but has not undergone production load or security certification. Authentication, persistence, and a database are intentionally not included.
