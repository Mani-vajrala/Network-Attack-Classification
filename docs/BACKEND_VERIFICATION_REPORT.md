# Backend Verification Report

**Verification date:** 2026-11-30  
**Scope:** Existing FastAPI backend and the saved final model. No model training, dataset edits, or ML artifact changes were made.

## Summary

The backend loaded the saved tuned Random Forest and fitted preprocessor and passed its full test suite. Live Uvicorn checks and in-process integration checks covered every endpoint, real training-split inputs, batch equivalence, input validation, startup degradation, and the 65-to-74 inference contract.

## Implemented endpoints

| Method and path | Verified behavior |
|---|---|
| `GET /health` | Reports `ok`, model state `loaded`, and model name `Tuned Random Forest`; model version is `null` because the saved metadata has no version. |
| `GET /api/v1/metadata` | Reports 65 ordered raw request features, 74 ordered transformed features, all 15 classes and IDs, `float32`, API-side preprocessing, and probability support. |
| `POST /api/v1/predict` | Accepts one flow of exactly 65 finite raw numeric features; returns class, encoded ID, confidence, all class probabilities, and model name. |
| `POST /api/v1/predict/batch` | Returns one prediction per flow. An eight-flow valid batch passed; configured maximum was 16 during the verification run. |

## Real training-record results

Inputs were selected from `dataset/raw/MachineLearningCVE/` and cross-checked against `dataset/processed/audit_train.parquet`. Their original labels were retained separately from API payloads; the `Label` column was not sent. The existing [sample_request.json](../backend/sample_request.json) is the BENIGN example. Two additional finite raw training records are retained in the test fixture [training_attack_samples.json](../backend/tests/fixtures/training_attack_samples.json).

| Original label | Raw source row (zero-based) | HTTP | Predicted class | Class ID | Confidence | Match |
|---|---:|---:|---|---:|---:|---|
| BENIGN | Wednesday-workingHours.pcap_ISCX.csv, 0 | 200 | BENIGN | 0 | 1.0 | Yes |
| DoS Hulk | Wednesday-workingHours.pcap_ISCX.csv, 74861 | 200 | DoS Hulk | 4 | 0.9999736417994338 | Yes |
| DDoS | Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv, 18885 | 200 | DDoS | 2 | 1.0 | Yes |

These are three example training records, not a held-out evaluation or a claim about model generalization.

## Inference and response checks

- Metadata reported 65 request features and 74 model features, with all 15 persisted labels and IDs matching the model artifacts.
- Feature order is checked by the model loader against both feature metadata and final-model metadata. A runtime spy verified one preprocessing call for a three-flow prediction batch, in raw input order.
- The model received a `(3, 74)` NumPy matrix with `float32` dtype. The saved fitted preprocessor was used; no second transformation was performed.
- Class IDs decoded consistently through the saved label encoder.
- For the three real examples, all 15 probability values were finite, summed to 1 within tolerance, and the reported class was the class with the highest probability.
- Two-flow and eight-flow batch outputs matched the corresponding single-flow results. The eight-flow batch returned exactly eight predictions.
- An isolated Uvicorn server started from `backend/` with `uvicorn app.main:app --reload` semantics on port 8001. Its lifespan completed and HTTP requests succeeded. The existing service on port 8000 was not modified.

## HTTP status verification

| Request/case | Actual status |
|---|---:|
| Health, metadata, valid single predictions | 200 |
| Valid two-flow and eight-flow batches | 200 |
| Missing feature / extra feature / incorrect feature count | 422 |
| String, `null`, NaN, positive infinity, negative infinity | 422 |
| Empty request, empty features, malformed JSON, incorrect structure | 422 |
| Empty batch | 422 |
| Batch larger than configured limit (17 with limit 16) | 413 |
| Model unavailable: health | 200, degraded/unavailable |
| Model unavailable or corrupt artifact: metadata/prediction | 503 |

Corrupt-artifact responses contained no local paths or stack traces. The missing-model behavior is also tested. Invalid values are rejected, not replaced with zero.

The label mapping returned by metadata is:

| Class | ID | Class | ID | Class | ID |
|---|---:|---|---:|---|---:|
| BENIGN | 0 | Bot | 1 | DDoS | 2 |
| DoS GoldenEye | 3 | DoS Hulk | 4 | DoS Slowhttptest | 5 |
| DoS slowloris | 6 | FTP-Patator | 7 | Heartbleed | 8 |
| Infiltration | 9 | PortScan | 10 | SSH-Patator | 11 |
| Web Attack - Brute Force | 12 | Web Attack - Sql Injection | 13 | Web Attack - XSS | 14 |

## Automated tests

Command run from `backend/`:

```powershell
python -m pytest tests -v
```

**Result: 29 passed, 0 failed, 0 skipped** (1.05 seconds in the final run).

Coverage includes health and metadata, saved-model predictions, single/batch response shape and equality, finite probabilities, all requested invalid input classes, empty and oversized batches, unavailable and corrupt artifacts, one model load per lifespan, one preprocessing pass per vectorized batch, `float32` model input, persisted label encoding, and the local React development CORS origin.

One non-failing `StarletteDeprecationWarning` is emitted by the installed `starlette.testclient`/`httpx` combination. It did not affect test or API results.

## Performance and reliability observations

One local in-process `TestClient` run measured approximately:

| Request | Observed duration |
|---|---:|
| BENIGN single flow | 71.968 ms |
| DoS Hulk single flow | 57.599 ms |
| DDoS single flow | 52.447 ms |
| Two-flow batch | 67.830 ms |
| Eight-flow batch | 55.394 ms |

These are individual local observations, not a benchmark, throughput guarantee, or production load test. The tests verified a single artifact load per application lifespan; prediction routes reuse the loaded bundle. Batch inference preprocesses and predicts vectors together. `MAX_BATCH_SIZE` remains environment-configurable (default 256). CORS accepts configured local React origins; no authentication or database has been added.

## Files created or modified for verification

- Updated `backend/README.md` with the complete project layout, setup/configuration, endpoints, actual sample request/response, validation behavior, artifact requirements, and test instructions.
- Updated `backend/tests/conftest.py` to use the real sample request and expose real attack training examples.
- Updated `backend/tests/test_health.py` for corrupt-artifact behavior.
- Updated `backend/tests/test_prediction.py` for invalid input, real-record single/batch equivalence, and larger batches.
- Added `backend/tests/test_runtime.py` for preprocessing order/count, float32 input, lifecycle loading, and CORS.
- Added `backend/tests/fixtures/training_attack_samples.json` containing two finite raw training rows with their source and original labels kept outside API payloads.
- Existing `backend/sample_request.json` was reused and verified; it was not changed during this verification.

No production model, preprocessor, label encoder, processed split, or original raw CSV was modified.

## Failures, skips, and limitations

- **Final pytest failures:** None.
- **Skipped tests:** None.
- **Failed final endpoint checks:** None.
- A preliminary exploratory 32-flow request received HTTP 413 because that check used a configured maximum of 16. This was the expected limit response; the valid larger-batch check was rerun with eight flows and passed.
- This verification does not establish production readiness. It did not include sustained load, concurrency, deployment hardening, authentication, or real-world traffic evaluation. The model version is not populated in the saved metadata.
