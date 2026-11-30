import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings


def test_metadata_exposes_model_and_both_feature_schemas(
    client: TestClient, settings: Settings
) -> None:
    response = client.get("/api/v1/metadata")

    assert response.status_code == 200
    body = response.json()
    feature_metadata_path = settings.feature_metadata_path
    feature_metadata = json.loads(
        Path(feature_metadata_path).read_text(encoding="utf-8")
    )
    assert body["expected_feature_count"] == 74
    assert body["expected_feature_names"] == feature_metadata["output_feature_names"]
    assert body["model_input_dtype"] == "float32"
    assert body["request_feature_count"] == 65
    assert len(body["request_feature_names"]) == 65
    assert body["request_value_type"] == "finite numeric"
    assert len(body["supported_attack_classes"]) == 15
    assert len(body["label_mapping"]) == 15
    assert body["label_mapping"] == {
        label: index
        for index, label in enumerate(feature_metadata["label_classes_ordered"])
    }
    assert body["prediction_probabilities_supported"] is True
    assert body["preprocessing_applied_by_api"] is True
    assert str(settings.project_root) not in response.text


def test_metadata_returns_503_if_model_is_unavailable(
    unavailable_client: TestClient,
) -> None:
    response = unavailable_client.get("/api/v1/metadata")

    assert response.status_code == 503
    assert response.json() == {"detail": "Model is unavailable"}
