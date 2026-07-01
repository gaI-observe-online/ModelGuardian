"""D6 Model Guardian — API Routes.

Model monitoring, drift detection, bias audit, and A/B testing endpoints.
"""
from __future__ import annotations
import time
from datetime import datetime
from typing import List, Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from d6_guard.api.schemas import (
    ModelRegisterRequest, ModelRegisterResponse, DriftDetectRequest, DriftDetectResponse,
    BiasAuditRequest, BiasAuditResponse, ABTestRequest, ABTestResponse,
    PerformanceRequest, PerformanceResponse, ModelListResponse
)
from d6_guard.core.auth import User, require_scope
from d6_guard.core.config import get_settings
from d6_guard.core.metrics import (
    record_request_latency, record_prediction_latency, record_drift,
    record_bias_violation, update_model_performance, record_ab_test_result
)
from d6_guard.domain.model_logic import ModelGuardian
from d6_guard.domain.model_models import ModelInfo, DriftType, BiasMetric

logger = structlog.get_logger()
router = APIRouter()

_guardian: Optional[ModelGuardian] = None

async def _get_guardian() -> ModelGuardian:
    global _guardian
    if _guardian is None:
        _guardian = ModelGuardian()
    return _guardian

@router.post("/models/register", response_model=ModelRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_model(
    request: ModelRegisterRequest,
    user: User = Depends(require_scope("write"))
) -> ModelRegisterResponse:
    start_time = time.perf_counter()
    guardian = await _get_guardian()
    model_info = ModelInfo(
        model_id=request.model_id, name=request.name, version=request.version,
        model_type=request.model_type, description=request.description,
        created_at=request.created_at or "", status="active", metadata=request.metadata
    )
    guardian.register_model(model_info)
    latency = time.perf_counter() - start_time
    record_request_latency("/models/register", "POST", latency)
    logger.info("model.registered", model_id=request.model_id, user_id=user.user_id)
    return ModelRegisterResponse(
        model_id=request.model_id, status="registered",
        timestamp=datetime.utcnow().isoformat()
    )

@router.get("/models", response_model=ModelListResponse)
async def list_models(
    user: User = Depends(require_scope("read"))
) -> ModelListResponse:
    guardian = await _get_guardian()
    models = list(guardian._models.values())
    return ModelListResponse(models=models, total=len(models))

@router.post("/drift/detect", response_model=DriftDetectResponse)
async def detect_drift(
    request: DriftDetectRequest,
    user: User = Depends(require_scope("monitor"))
) -> DriftDetectResponse:
    start_time = time.perf_counter()
    guardian = await _get_guardian()
    result = guardian.detect_drift(request.model_id, DriftType(request.drift_type))
    latency = time.perf_counter() - start_time
    record_request_latency("/drift/detect", "POST", latency)
    if result.is_drift:
        record_drift(request.model_id, request.drift_type)
    return DriftDetectResponse(
        model_id=result.model_id, drift_type=result.drift_type.value,
        drift_score=result.drift_score, is_drift=result.is_drift,
        features_drifted=result.features_drifted, timestamp=result.timestamp,
        details=result.details
    )

@router.post("/bias/audit", response_model=BiasAuditResponse)
async def audit_bias(
    request: BiasAuditRequest,
    user: User = Depends(require_scope("audit"))
) -> BiasAuditResponse:
    start_time = time.perf_counter()
    guardian = await _get_guardian()
    result = guardian.audit_bias(request.model_id, BiasMetric(request.metric))
    latency = time.perf_counter() - start_time
    record_request_latency("/bias/audit", "POST", latency)
    if result.is_violation:
        record_bias_violation(request.model_id, request.metric, "all")
    return BiasAuditResponse(
        model_id=result.model_id, metric=result.metric.value,
        score=result.score, is_violation=result.is_violation,
        group_scores=result.group_scores, timestamp=result.timestamp,
        details=result.details
    )

@router.post("/ab/test", response_model=ABTestResponse)
async def run_ab_test(
    request: ABTestRequest,
    user: User = Depends(require_scope("write"))
) -> ABTestResponse:
    start_time = time.perf_counter()
    guardian = await _get_guardian()
    from d6_guard.domain.model_models import ABTestConfig
    config = ABTestConfig(
        test_id=request.test_id, model_a_id=request.model_a_id,
        model_b_id=request.model_b_id, metric=request.metric,
        traffic_split=request.traffic_split, min_sample_size=request.min_sample_size,
        start_time=request.start_time, end_time=request.end_time
    )
    result = guardian.run_ab_test(config)
    latency = time.perf_counter() - start_time
    record_request_latency("/ab/test", "POST", latency)
    return ABTestResponse(
        test_id=result.test_id, model_a_id=result.model_a_id,
        model_b_id=result.model_b_id, metric=result.metric,
        model_a_mean=result.model_a_mean, model_b_mean=result.model_b_mean,
        improvement=result.improvement, p_value=result.p_value,
        is_significant=result.is_significant, winner=result.winner,
        sample_size_a=result.sample_size_a, sample_size_b=result.sample_size_b,
        timestamp=result.timestamp
    )

@router.get("/performance/{model_id}", response_model=PerformanceResponse)
async def get_performance(
    model_id: str,
    metric: str = "accuracy",
    user: User = Depends(require_scope("read"))
) -> PerformanceResponse:
    guardian = await _get_guardian()
    result = guardian.get_performance(model_id, metric)
    update_model_performance(model_id, metric, result.value)
    return PerformanceResponse(
        model_id=result.model_id, metric_name=result.metric_name,
        value=result.value, timestamp=result.timestamp, window=result.window
    )
