from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.schemas import ApiModel


class ReplayCreate(ApiModel):
    incident_id: str = Field(min_length=3, max_length=60)
    start_time: datetime | None = None
    end_time: datetime | None = None
    speed: Literal[0.5, 1.0, 2.0, 5.0] = 1.0

    @model_validator(mode="after")
    def validate_range(self) -> "ReplayCreate":
        if self.start_time and self.end_time and self.start_time > self.end_time:
            raise ValueError("startTime must not be after endTime")
        return self


class ReplaySeek(ApiModel):
    event_time: datetime


class ReplaySpeed(ApiModel):
    speed: Literal[0.5, 1.0, 2.0, 5.0]


class ReplaySessionResponse(ApiModel):
    replay_id: str
    incident_id: str
    start_time: datetime
    end_time: datetime
    speed: float
    status: str
    current_index: int
    total_events: int
    current_event_time: datetime | None
    created_by: str
    started_at: datetime | None
    paused_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
