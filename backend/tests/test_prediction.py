import json
import math
from typing import Dict

import pytest
from fastapi.testclient import TestClient


def test_single_prediction_returns_class_id_and_probabilities(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    response = client.post("/api/v1/predict", json=valid_payload)
    class_mapping = client.get("/api/v1/metadata").json()["label_mapping"]

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "predicted_class",
        "predicted_class_id",
        "confidence",
        "probabilities",
        "model_name",
    }
    assert body["predicted_class"] in body["probabilities"]
    assert body["predicted_class_id"] == class_mapping[body["predicted_class"]]
    assert body["model_name"] == "Tuned Random Forest"
    assert len(body["probabilities"]) == 15
    assert all(math.isfinite(value) for value in body["probabilities"].values())
    assert sum(body["probabilities"].values()) == pytest.approx(1.0)
    assert body["confidence"] == pytest.approx(max(body["probabilities"].values()))
    assert body["predicted_class"] == max(
        body["probabilities"], key=body["probabilities"].get
    )


def test_missing_feature_is_rejected(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    request = json.loads(json.dumps(valid_payload))
    removed = next(iter(request["features"]))
    del request["features"][removed]

    response = client.post("/api/v1/predict", json=request)

    assert response.status_code == 422
    assert removed in response.json()["detail"]["missing_features"]


def test_extra_feature_is_rejected(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    request = json.loads(json.dumps(valid_payload))
    request["features"]["unexpected_feature"] = 1.0

    response = client.post("/api/v1/predict", json=request)

    assert response.status_code == 422
    assert response.json()["detail"]["extra_features"] == ["unexpected_feature"]


@pytest.mark.parametrize("non_finite", [float("nan"), float("inf"), float("-inf")])
def test_nan_and_infinity_are_rejected(
    client: TestClient,
    valid_payload: Dict[str, object],
    non_finite: float,
) -> None:
    request = json.loads(json.dumps(valid_payload))
    feature_name = next(iter(request["features"]))
    request["features"][feature_name] = non_finite

    response = client.post(
        "/api/v1/predict",
        content=json.dumps(request, allow_nan=True),
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422


def test_invalid_numeric_value_is_rejected(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    request = json.loads(json.dumps(valid_payload))
    request["features"][next(iter(request["features"]))] = "not-a-number"

    response = client.post("/api/v1/predict", json=request)

    assert response.status_code == 422


def test_null_feature_value_is_rejected(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    request = json.loads(json.dumps(valid_payload))
    request["features"][next(iter(request["features"]))] = None

    response = client.post("/api/v1/predict", json=request)

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("feature_name", "value"),
    [("Flow Duration", 10**400), ("Fwd PSH Flags", 1e308)],
)
def test_numeric_values_outside_supported_range_are_rejected(
    client: TestClient,
    valid_payload: Dict[str, object],
    feature_name: str,
    value: object,
) -> None:
    request = json.loads(json.dumps(valid_payload))
    request["features"][feature_name] = value

    response = client.post("/api/v1/predict", json=request)

    assert response.status_code == 422
    assert response.json()["detail"]["invalid_numeric_features"]


def test_empty_request_and_empty_features_are_rejected(
    client: TestClient,
) -> None:
    empty_body_response = client.post(
        "/api/v1/predict", content=b"", headers={"content-type": "application/json"}
    )
    empty_object_response = client.post("/api/v1/predict", json={})
    empty_features_response = client.post(
        "/api/v1/predict", json={"features": {}}
    )

    assert empty_body_response.status_code == 422
    assert empty_object_response.status_code == 422
    assert empty_features_response.status_code == 422
    assert empty_features_response.json()["detail"]["missing_features"]


@pytest.mark.parametrize(
    "request_body",
    [
        {"features": []},
        {"features": {}, "unexpected_top_level": True},
        [],
    ],
)
def test_incorrect_request_structure_is_rejected(
    client: TestClient, request_body: object
) -> None:
    response = client.post("/api/v1/predict", json=request_body)

    assert response.status_code == 422


def test_batch_prediction_returns_one_result_per_flow(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    response = client.post(
        "/api/v1/predict/batch",
        json={"flows": [valid_payload, valid_payload]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["predictions"]) == 2


def test_batch_matches_single_predictions_for_real_training_flows(
    client: TestClient,
    valid_payload: Dict[str, object],
    real_attack_samples: list,
) -> None:
    payloads = [valid_payload] + [
        {"features": sample["features"]} for sample in real_attack_samples
    ]
    assert [sample["original_label"] for sample in real_attack_samples] == [
        "DoS Hulk",
        "DDoS",
    ]
    assert all(len(payload["features"]) == 65 for payload in payloads)

    single_responses = [
        client.post("/api/v1/predict", json=payload) for payload in payloads
    ]
    batch_response = client.post(
        "/api/v1/predict/batch", json={"flows": payloads}
    )

    assert all(response.status_code == 200 for response in single_responses)
    assert batch_response.status_code == 200
    batch_body = batch_response.json()
    assert batch_body["count"] == len(payloads)
    assert len(batch_body["predictions"]) == len(payloads)
    assert batch_body["predictions"] == [
        response.json() for response in single_responses
    ]
    for prediction in batch_body["predictions"]:
        assert set(prediction) == {
            "predicted_class",
            "predicted_class_id",
            "confidence",
            "probabilities",
            "model_name",
        }
        assert all(
            math.isfinite(value)
            for value in prediction["probabilities"].values()
        )
        assert sum(prediction["probabilities"].values()) == pytest.approx(1.0)


def test_larger_batch_returns_one_prediction_per_flow(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    flows = [valid_payload] * 8

    response = client.post("/api/v1/predict/batch", json={"flows": flows})

    assert response.status_code == 200
    assert response.json()["count"] == len(flows)
    assert len(response.json()["predictions"]) == len(flows)


def test_empty_batch_is_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/predict/batch", json={"flows": []})

    assert response.status_code == 422


def test_oversized_batch_is_rejected(
    client: TestClient, valid_payload: Dict[str, object]
) -> None:
    response = client.post(
        "/api/v1/predict/batch",
        json={"flows": [valid_payload] * 17},
    )

    assert response.status_code == 413
    assert "maximum allowed is 16" in response.json()["detail"]


def test_prediction_returns_503_if_model_is_unavailable(
    unavailable_client: TestClient, valid_payload: Dict[str, object]
) -> None:
    response = unavailable_client.post("/api/v1/predict", json=valid_payload)

    assert response.status_code == 503
    assert response.json() == {"detail": "Model is unavailable"}


def test_prediction_rejects_malformed_json(client: TestClient) -> None:
    response = client.post(
        "/api/v1/predict",
        content='{"features":',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
