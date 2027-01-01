from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ReplayStatus = Literal[
    "created",
    "running",
    "paused",
    "completed",
    "failed",
]


class ReplayCreateRequest(BaseModel):
    dataset: str
    interval: float = Field(default=1.0, ge=0.1, le=10.0)


class ReplaySession(BaseModel):
    session_id: str
    dataset: str
    status: ReplayStatus
    current_event: int = 0
    total_events: int = 0
    interval: float
    created_at: datetime


class ReplayEvent(BaseModel):
    event_id: int
    stage: str
    event_type: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime


class LiveRunRequest(BaseModel):
    date: str
    puzzle_id: str | None = None
    strategy_version: int = Field(default=0, ge=0, le=5)
