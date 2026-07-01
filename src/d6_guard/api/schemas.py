"""D6 Model Guardian — API Schemas.

Pydantic v2 models for API request/response validation.
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class ModelRegisterRequest(BaseModel):
    model_id: str = Field(...)
    name: str = Field(...)
    version: str = Field(...)
    model_type: str = Field(...)
    description: Optional[str] = Field(default=None)
    created_at: Optional[str] = Field(default=None)
    metadata: Optional[Dict[str, Any]] = Field(default=None)

class ModelRegisterResponse(BaseModel):
    model_id: str = Field(...)
    status: str = Field(...)
    timestamp: str = Field(...)

class ModelListResponse(BaseModel):
    models: List[Any] = Field(default_factory=list)
    total: int = Field(...)

class DriftDetectRequest(BaseModel):
    model_id: str = Field(...)
    drift_type: str = Field(default="data")
    features: Optional[List[str]] = Field(default=None)

class DriftDetectResponse(BaseModel):
    model_id: str = Field(...)
    drift_type: str = Field(...)
    drift_score: float = Field(...)
    is_drift: bool = Field(...)
    features_drifted: List[str] = Field(default_factory=list)
    timestamp: str = Field(...)
    details: Optional[Dict[str, Any]] = Field(default=None)

class BiasAuditRequest(BaseModel):
    model_id: str = Field(...)
    metric: str = Field(default="demographic_parity")
    groups: Optional[List[str]] = Field(default=None)

class BiasAuditResponse(BaseModel):
    model_id: str = Field(...)
    metric: str = Field(...)
    score: float = Field(...)
    is_violation: bool = Field(...)
    group_scores: Dict[str, float] = Field(default_factory=dict)
    timestamp: str = Field(...)
    details: Optional[Dict[str, Any]] = Field(default=None)

class ABTestRequest(BaseModel):
    test_id: str = Field(...)
    model_a_id: str = Field(...)
    model_b_id: str = Field(...)
    metric: str = Field(...)
    traffic_split: float = Field(default=0.5)
    min_sample_size: int = Field(default=1000)
    start_time: Optional[str] = Field(default=None)
    end_time: Optional[str] = Field(default=None)

class ABTestResponse(BaseModel):
    test_id: str = Field(...)
    model_a_id: str = Field(...)
    model_b_id: str = Field(...)
    metric: str = Field(...)
    model_a_mean: float = Field(...)
    model_b_mean: float = Field(...)
    improvement: float = Field(...)
    p_value: float = Field(...)
    is_significant: bool = Field(...)
    winner: Optional[str] = Field(default=None)
    sample_size_a: int = Field(...)
    sample_size_b: int = Field(...)
    timestamp: str = Field(...)

class PerformanceRequest(BaseModel):
    model_id: str = Field(...)
    metric: str = Field(default="accuracy")
    window: str = Field(default="1h")

class PerformanceResponse(BaseModel):
    model_id: str = Field(...)
    metric_name: str = Field(...)
    value: float = Field(...)
    timestamp: str = Field(...)
    window: str = Field(...)
