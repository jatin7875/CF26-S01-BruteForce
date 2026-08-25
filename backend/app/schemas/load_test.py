from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.schemas import ApiModel


class LoadTestRunCreate(ApiModel):
    status: Literal["COMPLETED", "FAILED"] = "COMPLETED"
    scenario: Literal["BASELINE", "MODERATE", "STRESS", "SPIKE", "DUPLICATE", "SCALE_OUT", "FAILURE"]
    virtual_users: int = Field(ge=1, le=100_000)
    consumer_count: int = Field(1, ge=0, le=1000)
    duration_seconds: float = Field(gt=0)
    requests_per_second: float = Field(ge=0)
    average_latency_ms: float = Field(ge=0)
    p95_latency_ms: float = Field(ge=0)
    error_rate: float = Field(ge=0, le=1)
    processed_per_second: float = Field(ge=0)
    consumer_lag: int = Field(ge=0)
    duplicate_count: int = Field(0, ge=0)
    started_at: datetime
    completed_at: datetime
    samples: list[dict[str, Any]] = Field(default_factory=list, max_length=10_000)
    notes: str | None = Field(None, max_length=500)


class LoadTestRunResponse(LoadTestRunCreate):
    run_id: str
    created_by: str
    created_at: datetime
