"""D6 Model Guardian — Domain Models."""
from __future__ import annotations
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class DriftType(str, Enum):
    DATA = "data"
    CONCEPT = "concept"
    FEATURE = "feature"
    LABEL = "label"

class BiasMetric(str, Enum):
    DEMOGRAPHIC_PARITY = "demographic_parity"
    EQUALIZED_ODDS = "equalized_odds"
    EQUAL_OPPORTUNITY = "equal_opportunity"
    CALIBRATION = "calibration"

class Verdict(str, Enum):
    VERIFIED = "verified"
    PARTIALLY_VERIFIED = "partially_verified"
    UNVERIFIED = "unverified"
    CONTRADICTED = "contradicted"
    HALLUCINATION = "hallucination"

class ModelInfo(BaseModel):
    model_id: str = Field(...)
    name: str = Field(...)
    version: str = Field(...)
    model_type: str = Field(...)
    description: Optional[str] = Field(default=None)
    created_at: str = Field(...)
    status: str = Field(default="active")
    metadata: Optional[Dict[str, Any]] = Field(default=None)

class PredictionLog(BaseModel):
    prediction_id: str = Field(...)
    model_id: str = Field(...)
    input_features: Dict[str, Any] = Field(...)
    predicted_value: Any = Field(...)
    actual_value: Optional[Any] = Field(default=None)
    timestamp: str = Field(...)
    latency_ms: Optional[float] = Field(default=None)

class DriftResult(BaseModel):
    model_id: str = Field(...)
    drift_type: DriftType = Field(...)
    drift_score: float = Field(..., ge=0.0, le=1.0)
    threshold: float = Field(...)
    is_drift: bool = Field(...)
    features_drifted: List[str] = Field(default_factory=list)
    timestamp: str = Field(...)
    details: Optional[Dict[str, Any]] = Field(default=None)

class BiasResult(BaseModel):
    model_id: str = Field(...)
    metric: BiasMetric = Field(...)
    score: float = Field(..., ge=0.0, le=1.0)
    threshold: float = Field(...)
    is_violation: bool = Field(...)
    group_scores: Dict[str, float] = Field(default_factory=dict)
    timestamp: str = Field(...)
    details: Optional[Dict[str, Any]] = Field(default=None)

class ABTestConfig(BaseModel):
    test_id: str = Field(...)
    model_a_id: str = Field(...)
    model_b_id: str = Field(...)
    metric: str = Field(...)
    traffic_split: float = Field(default=0.5, ge=0.0, le=1.0)
    min_sample_size: int = Field(default=1000)
    start_time: str = Field(...)
    end_time: Optional[str] = Field(default=None)
    status: str = Field(default="running")

class ABTestResult(BaseModel):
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

class PerformanceMetric(BaseModel):
    model_id: str = Field(...)
    metric_name: str = Field(...)
    value: float = Field(...)
    timestamp: str = Field(...)
    window: str = Field(default="1h")
