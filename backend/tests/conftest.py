import json
from dataclasses import replace
from pathlib import Path
from typing import Dict, Iterator, List

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture(scope="module")
def settings() -> Settings:
    resolved = Settings.from_env()
    return replace(resolved, max_batch_size=16)


@pytest.fixture(scope="module")
def client(settings: Settings) -> Iterator[TestClient]:
    application = create_app(settings)
    with TestClient(application) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def valid_payload(client: TestClient) -> Dict[str, object]:
    sample_path = Path(__file__).resolve().parents[1] / "sample_request.json"
    return json.loads(sample_path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def real_attack_samples() -> List[Dict[str, object]]:
    samples_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "training_attack_samples.json"
    )
    return json.loads(samples_path.read_text(encoding="utf-8"))


@pytest.fixture
def unavailable_client(
    settings: Settings, tmp_path: Path
) -> Iterator[TestClient]:
    unavailable_settings = replace(
        settings, model_path=tmp_path / "missing-final-model.joblib"
    )
    application = create_app(unavailable_settings)
    with TestClient(application) as test_client:
        yield test_client
