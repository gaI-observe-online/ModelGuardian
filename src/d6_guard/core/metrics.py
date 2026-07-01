"""D6 Model Guardian — Core Metrics.

Prometheus metrics for observability.
"""
from __future__ import annotations
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import APIRouter, Response

router = APIRouter()

request_latency = Histogram(
    "d6_guard_request_latency_seconds", "Request latency in seconds",
    ["path", "method"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)
request_count = Counter(
    "d6_guard_requests_total", "Total requests", ["path", "method", "status_code"]
)

prediction_latency = Histogram(
    "d6_guard_prediction_latency_seconds", "Prediction latency",
    ["model_id"], buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0],
)
drift_detected = Counter(
    "d6_guard_drift_detected_total", "Drift detection events", ["model_id", "drift_type"]
)
bias_violations = Counter(
    "d6_guard_bias_violations_total", "Bias violations", ["model_id", "metric", "group"]
)
model_performance = Gauge(
    "d6_guard_model_performance", "Model performance score", ["model_id", "metric"]
)
ab_test_results = Counter(
    "d6_guard_ab_test_results_total", "A/B test results", ["test_id", "variant", "outcome"]
)
active_models = Gauge(
    "d6_guard_active_models", "Number of active models", ["status"]
)
health_status = Gauge(
    "d6_guard_health_status", "Health check status", ["check"]
)

def record_request_latency(path: str, method: str, latency: float) -> None:
    request_latency.labels(path=path, method=method).observe(latency)

def record_prediction_latency(model_id: str, latency: float) -> None:
    prediction_latency.labels(model_id=model_id).observe(latency)

def record_drift(model_id: str, drift_type: str) -> None:
    drift_detected.labels(model_id=model_id, drift_type=drift_type).inc()

def record_bias_violation(model_id: str, metric: str, group: str) -> None:
    bias_violations.labels(model_id=model_id, metric=metric, group=group).inc()

def update_model_performance(model_id: str, metric: str, value: float) -> None:
    model_performance.labels(model_id=model_id, metric=metric).set(value)

metrics_router = APIRouter()

@metrics_router.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
