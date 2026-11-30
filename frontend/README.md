# Network Intrusion Detection Frontend

React and TypeScript single-page application for the FastAPI intrusion-classification API.

## Architecture

- `src/App.tsx` provides the application shell, page navigation, backend status, and session-history reset.
- `src/pages/` contains Dashboard, Single Prediction, Batch Prediction, Analytics, API Status, and About pages.
- `src/components/` contains shared layout and UI components.
- `src/services/` contains Axios-based API calls for health, metadata, single-flow, and batch prediction.
- `src/context/` and `src/hooks/` keep predictions in browser-memory session state; they are not saved to a database.
- `src/types/` defines the API and session contracts.
- `public/training_samples.json` provides verified CICIDS2017 training examples for the single-prediction sample loader; `public/sample_request.json` is a complete raw request example.

## Technology stack

- React 19 and TypeScript
- Vite
- Tailwind CSS v4
- Recharts, Lucide React
- Axios and Papa Parse

## Installation

Run from the repository root:

```powershell
npm ci --prefix frontend
Copy-Item frontend\.env.example frontend\.env
```

Node.js and npm must be installed. The lockfile is `frontend/package-lock.json`.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8001` | FastAPI base URL |
| `VITE_MAX_BATCH_SIZE` | `256` | Maximum number of flows per frontend API chunk; keep at or below backend `MAX_BATCH_SIZE` |

Vite exposes `VITE_` variables in browser code. Do not put credentials or other secrets in them.

## Start the application

First start the backend from a separate terminal, using the project-root Python virtual environment:

```powershell
Set-Location .\backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Then start the frontend from another terminal:

```powershell
Set-Location .\frontend
npm run dev
```

Open the Vite URL shown in the terminal, normally `http://localhost:5173`. The backend CORS defaults allow this local origin. See [`backend/README.md`](../backend/README.md) for backend environment settings and artifact requirements.

## Production build and checks

Run in `frontend/`:

```powershell
npm run build
npm run lint
npm run preview
```

`npm run build` runs TypeScript project checks and creates static output in `frontend/dist/`. `npm run lint` invokes Oxlint; ESLint is not configured in this project. The built frontend needs the API URL configured at build time.

## Features

- **Dashboard:** live current-session counts, attack distribution, recent activity, and quick navigation actions. It does not show fabricated historical traffic.
- **Single Prediction:** loads the exact 65 raw feature names from `/api/v1/metadata`, supports manual entry, can populate fields from real BENIGN/attack training examples, and displays the returned class and probabilities.
- **Batch Prediction:** parses CSV files, validates the exact API feature schema, previews rows, submits bounded batches, displays results in input order by default, supports filtering/sorting, and prepares CSV export.
- **Analytics:** visualizes only predictions collected during the current browser session.
- **API Status:** shows health, model state, feature counts, supported classes, preprocessing, and probability metadata.
- **About:** explains the application and project scope.

Predictions are held in memory for the current page session. Clearing history removes them; refreshing the page also resets the in-memory history.

## API contract

The API request has a `features` object containing exactly 65 **raw** numeric flow features. Use [`public/sample_request.json`](public/sample_request.json) for a complete payload; an abbreviated feature object is not a valid request. The API applies the saved preprocessor once to transform raw inputs to the model's 74 ordered features. Do not submit the transformed columns.

Batch requests wrap complete flows as `{"flows": [{"features": { ... }}]}`. CSV headers must match all 65 names returned by metadata. The backend rejects missing/extra features and non-finite numbers; it does not replace invalid data with zero. See [`backend/README.md`](../backend/README.md) for response schemas, error status codes, and runnable PowerShell request examples.

## Verification

The latest recorded frontend build and lint checks passed. The project still has a non-fatal Vite warning for the approximately 804 KB minified main chunk. See [`docs/FINAL_PROJECT_VERIFICATION_REPORT.md`](../docs/FINAL_PROJECT_VERIFICATION_REPORT.md) for the recorded verification scope and limitations.
