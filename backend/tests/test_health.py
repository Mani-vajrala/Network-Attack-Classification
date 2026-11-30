from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_reports_loaded_model(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loading_status"] == "loaded"
    assert body["model_name"] == "Tuned Random Forest"
    assert "model_version" in body


def test_health_remains_available_when_model_is_unavailable(
    unavailable_client: TestClient,
) -> None:
    response = unavailable_client.get("/health")

    assert response.status_code == 200
    assert response.json()["model_loading_status"] == "unavailable"


def test_corrupt_model_artifact_degrades_without_exposing_local_paths(
    settings,
    tmp_path: Path,
    valid_payload,
) -> None:
    corrupt_model = tmp_path / "corrupt-model.joblib"
    corrupt_model.write_bytes(b"not a valid joblib artifact")
    broken_settings = replace(settings, model_path=corrupt_model)

    with TestClient(create_app(broken_settings)) as client:
        health = client.get("/health")
        metadata = client.get("/api/v1/metadata")
        prediction = client.post("/api/v1/predict", json=valid_payload)

    assert health.status_code == 200
    assert health.json()["model_loading_status"] == "unavailable"
    assert metadata.status_code == 503
    assert prediction.status_code == 503
    for response in (health, metadata, prediction):
        assert str(tmp_path) not in response.text
        assert "Traceback" not in response.text
