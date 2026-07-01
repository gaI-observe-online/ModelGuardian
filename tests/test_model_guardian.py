"""D6 Model Guardian — Tests."""
from __future__ import annotations
import pytest
from fastapi.testclient import TestClient
from d6_guard.main import create_app
from d6_guard.domain.model_logic import ModelGuardian, DriftDetector, BiasAuditor, ABTestFramework
from d6_guard.domain.model_models import (
    ModelInfo, DriftType, BiasMetric, ABTestConfig, ABTestResult
)

@pytest.fixture
def app():
    return create_app()

@pytest.fixture
def client(app):
    return TestClient(app)

@pytest.fixture
def guardian():
    g = ModelGuardian()
    model_info = ModelInfo(
        model_id="test-model", name="Test Model", version="1.0.0",
        model_type="classification", created_at="2024-01-01T00:00:00Z"
    )
    g.register_model(model_info)
    return g

class TestHealthEndpoints:
    def test_health(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "pass"
        assert data["persona_id"] == "d6"

    def test_ready(self, client: TestClient) -> None:
        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("pass", "fail", "warn")

    def test_metrics(self, client: TestClient) -> None:
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "d6_guard_" in response.text

class TestModelRegistration:
    def test_register_model(self, client: TestClient) -> None:
        payload = {
            "model_id": "model-001",
            "name": "Test Model",
            "version": "1.0.0",
            "model_type": "classification"
        }
        response = client.post("/api/v1/models/register", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["model_id"] == "model-001"
        assert data["status"] == "registered"

    def test_list_models(self, client: TestClient) -> None:
        response = client.get("/api/v1/models")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data

class TestDriftDetection:
    def test_detect_drift(self, client: TestClient) -> None:
        # First register a model
        client.post("/api/v1/models/register", json={
            "model_id": "drift-model",
            "name": "Drift Model",
            "version": "1.0.0",
            "model_type": "classification"
        })
        
        payload = {
            "model_id": "drift-model",
            "drift_type": "data"
        }
        response = client.post("/api/v1/drift/detect", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "drift_score" in data
        assert "is_drift" in data

class TestBiasAudit:
    def test_audit_bias(self, client: TestClient) -> None:
        client.post("/api/v1/models/register", json={
            "model_id": "bias-model",
            "name": "Bias Model",
            "version": "1.0.0",
            "model_type": "classification"
        })
        
        payload = {
            "model_id": "bias-model",
            "metric": "demographic_parity"
        }
        response = client.post("/api/v1/bias/audit", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert "is_violation" in data

class TestABTesting:
    def test_ab_test(self, client: TestClient) -> None:
        payload = {
            "test_id": "ab-001",
            "model_a_id": "model-a",
            "model_b_id": "model-b",
            "metric": "accuracy",
            "min_sample_size": 100
        }
        response = client.post("/api/v1/ab/test", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "p_value" in data
        assert "is_significant" in data
        assert "winner" in data

class TestDomainLogic:
    def test_drift_detector(self) -> None:
        detector = DriftDetector(threshold=0.05)
        import numpy as np
        ref = np.random.normal(0, 1, 1000)
        curr = np.random.normal(0, 1, 1000)
        p_value, is_drift = detector.detect_kolmogorov_smirnov(ref, curr)
        assert 0.0 <= p_value <= 1.0

    def test_bias_auditor(self) -> None:
        auditor = BiasAuditor(threshold=0.1)
        import numpy as np
        preds = np.random.randint(0, 2, 1000)
        groups = np.random.choice(["A", "B"], 1000)
        score, group_scores = auditor.demographic_parity(preds, groups)
        assert score >= 0.0
        assert len(group_scores) > 0

    def test_ab_test_framework(self) -> None:
        framework = ABTestFramework()
        import numpy as np
        config = ABTestConfig(
            test_id="test-001", model_a_id="a", model_b_id="b",
            metric="accuracy", start_time="2024-01-01T00:00:00Z"
        )
        a_results = np.random.normal(0.8, 0.1, 1000)
        b_results = np.random.normal(0.85, 0.1, 1000)
        result = framework.run_test(config, a_results, b_results)
        assert isinstance(result, ABTestResult)
