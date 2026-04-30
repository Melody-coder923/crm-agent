"""HTTP API request and response models."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AgentQueryRequest(BaseModel):
    query: str = Field(min_length=1)


class AgentQueryResponse(BaseModel):
    topic: str
    action: str
    action_input: dict[str, Any]
    action_output: dict[str, Any]
    verified: bool
    verification_reasons: list[str]
    response: str
    data_source: str
    extraction_mode: str
    generation_mode: str
    audit_id: int
    latency_ms: int


class ExecuteActionRequest(BaseModel):
    action_name: str
    input: dict[str, Any] = Field(default_factory=dict)


class ExecuteActionResponse(BaseModel):
    action: str
    output: dict[str, Any]
    verified: bool
    verification_reasons: list[str]


class HealthResponse(BaseModel):
    status: str
    data_source: str
    llm_enabled: bool
