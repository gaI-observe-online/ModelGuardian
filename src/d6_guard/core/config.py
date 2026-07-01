"""D6 Model Guardian — Configuration and Settings."""
from __future__ import annotations
from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")
    app_name: str = "d6-model-guardian"
    app_version: str = "1.0.0"
    persona_id: str = "d6"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = Field(default=8000)
    workers: int = 1
    reload: bool = False
    cors_origins: List[str] = ["*"]
    jwt_algorithm: str = "RS256"
    jwt_public_key: str = ""
    jwt_audience: str = "gai-observe"
    jwt_issuer: str = "keycloak"
    require_auth: bool = False
    drift_threshold: float = Field(default=0.05, ge=0.0, le=1.0)
    bias_threshold: float = Field(default=0.1, ge=0.0, le=1.0)
    performance_degradation_threshold: float = Field(default=0.1, ge=0.0, le=1.0)
    redis_url: str = "redis://localhost:6379/0"
    postgres_url: str = "postgresql://user:pass@localhost:5432/gai_observe"
    timescale_url: str = "postgresql://user:pass@localhost:5433/gai_observe"
    log_level: str = "INFO"
    log_format: str = "json"
    metrics_port: int = 9090
    tracing_enabled: bool = False
    jaeger_endpoint: str = ""
    slo_latency_ms: float = 3000.0
    slo_availability: float = 99.9

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"environment must be one of {allowed}")
        return v.lower()

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

@lru_cache
def get_settings() -> Settings:
    return Settings()
