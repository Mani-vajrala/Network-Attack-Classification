from typing import Dict

import numpy as np
from fastapi.testclient import TestClient

from app import main as main_module
import app.predictor as predictor_module
from app.predictor import predict_flows


def test_preprocessing_runs_once_in_model_feature_order_and_casts_to_float32(
    client: TestClient,
    valid_payload: Dict[str, object],
    monkeypatch,
) -> None:
    bundle = client.app.state.model_bundle
    original_preprocess = predictor_module.preprocess_inference_batch
    preprocess_calls = []
    model_inputs = []
    original_model_predict = bundle.model.predict

    def observe_preprocessor(raw_frame, preprocessor):
        preprocess_calls.append(list(raw_frame.columns))
        return original_preprocess(raw_frame, preprocessor)

    def observe_model_input(matrix):
        model_inputs.append((matrix.dtype, matrix.shape))
        return original_model_predict(matrix)

    monkeypatch.setattr(
        predictor_module, "preprocess_inference_batch", observe_preprocessor
    )
    monkeypatch.setattr(bundle.model, "predict", observe_model_input)

    results = predict_flows(
        bundle, [valid_payload["features"]] * 3
    )

    assert len(preprocess_calls) == 1
    assert preprocess_calls[0] == bundle.input_feature_names
    assert bundle.model_feature_names == [
        str(name) for name in bundle.preprocessor.get_feature_names_out()
    ]
    assert model_inputs == [(np.dtype("float32"), (3, 74))]
    assert len(results) == 3
    assert all(
        result.predicted_class_id
        == bundle.label_encoder.transform([result.predicted_class])[0]
        for result in results
    )


def test_model_bundle_is_loaded_once_per_lifespan(
    client: TestClient,
    settings,
    valid_payload: Dict[str, object],
    monkeypatch,
) -> None:
    bundle = client.app.state.model_bundle
    load_calls = []

    def counted_load(_settings):
        load_calls.append(_settings)
        return bundle

    monkeypatch.setattr(main_module, "load_model_bundle", counted_load)
    application = main_module.create_app(settings)

    with TestClient(application) as lifespan_client:
        assert len(load_calls) == 1
        first = lifespan_client.post("/api/v1/predict", json=valid_payload)
        second = lifespan_client.post("/api/v1/predict", json=valid_payload)
        assert first.status_code == 200
        assert second.status_code == 200
        assert len(load_calls) == 1


def test_local_frontend_origin_is_allowed(
    client: TestClient,
) -> None:
    response = client.options(
        "/api/v1/predict",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )
