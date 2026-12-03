from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ApplicationCreate(ORMModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    framework: str | None = None
    environment: Literal["Production", "Staging", "Development"] = "Development"
    status: Literal["active", "inactive", "deprecated"] = "active"
    metadata: dict[str, Any] = Field(default_factory=dict)


class ApplicationUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    framework: str | None = None
    environment: Literal["Production", "Staging", "Development"] | None = None
    status: Literal["active", "inactive", "deprecated"] | None = None
    metadata: dict[str, Any] | None = None


class ApplicationOut(ORMModel):
    id: UUID
    name: str
    description: str | None = None
    framework: str | None = None
    environment: Literal["Production", "Staging", "Development"]
    status: Literal["active", "inactive", "deprecated"]
    created_at: datetime
    updated_at: datetime
    request_count: int = 0
    average_latency_ms: float = 0
    error_rate: float = 0


class TraceCreate(ORMModel):
    application_id: UUID
    trace_id: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=1, max_length=255)
    status: Literal["success", "error", "running"] = "running"
    start_time: datetime
    end_time: datetime | None = None
    duration: int | None = Field(default=None, ge=0)
    model_name: str | None = None
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    estimated_cost: float = Field(default=0, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TraceOut(ORMModel):
    id: UUID
    application_id: UUID
    trace_id: str
    name: str
    status: Literal["success", "error", "running"]
    start_time: datetime
    end_time: datetime | None = None
    duration: int | None = None
    model_name: str | None = None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: float


class SpanCreate(ORMModel):
    parent_span_id: UUID | None = None
    name: str = Field(min_length=1, max_length=255)
    span_type: str = Field(min_length=1, max_length=64)
    status: Literal["success", "error", "running"] = "running"
    start_time: datetime
    end_time: datetime | None = None
    duration: int | None = Field(default=None, ge=0)
    input_data: dict[str, Any] | None = None
    output_data: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SpanOut(ORMModel):
    id: UUID
    trace_id: UUID
    parent_span_id: UUID | None = None
    name: str
    span_type: str
    status: Literal["success", "error", "running"]
    start_time: datetime
    end_time: datetime | None = None
    duration: int | None = None
    input_data: dict[str, Any] | None = None
    output_data: dict[str, Any] | None = None


class EventCreate(ORMModel):
    application_id: UUID
    event_type: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    severity: Literal["debug", "info", "warning", "error", "critical"] = "info"
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime | None = None


class EventOut(ORMModel):
    id: UUID
    application_id: UUID
    event_type: str
    message: str
    severity: Literal["debug", "info", "warning", "error", "critical"]
    timestamp: datetime


class LogCreate(ORMModel):
    application_id: UUID
    trace_id: UUID | None = None
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"] = "INFO"
    message: str = Field(min_length=1)
    source: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime | None = None


class LogOut(ORMModel):
    id: UUID
    application_id: UUID
    trace_id: UUID | None = None
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"]
    message: str
    source: str | None = None
    timestamp: datetime


class MetricCreate(ORMModel):
    application_id: UUID
    metric_name: str = Field(min_length=1, max_length=255)
    metric_value: float
    unit: str | None = None
    timestamp: datetime | None = None
    labels: dict[str, str] = Field(default_factory=dict)


class MetricOut(ORMModel):
    id: UUID
    application_id: UUID
    metric_name: str
    metric_value: float
    unit: str | None = None
    labels: dict[str, str]
    timestamp: datetime


class TestRunCreate(ORMModel):
    __test__ = False
    application_id: UUID
    name: str = Field(min_length=1, max_length=255)
    status: Literal["passed", "failed", "running"] = "running"
    total_tests: int = Field(default=0, ge=0)
    passed_tests: int = Field(default=0, ge=0)
    failed_tests: int = Field(default=0, ge=0)
    start_time: datetime
    completion_time: datetime | None = None
    summary: dict[str, Any] = Field(default_factory=dict)


class TestRunOut(ORMModel):
    __test__ = False
    id: UUID
    application_id: UUID
    name: str
    status: Literal["passed", "failed", "running"]
    total_tests: int
    passed_tests: int
    failed_tests: int
    start_time: datetime
    completion_time: datetime | None = None
    summary: dict[str, Any]


class IncidentCreate(ORMModel):
    application_id: UUID
    trace_id: UUID | None = None
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["investigating", "monitoring", "resolved"] = "investigating"
    incident_type: str = Field(default="general", max_length=64)
    created_at: datetime | None = None
    resolved_at: datetime | None = None


class IncidentUpdate(ORMModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    severity: Literal["low", "medium", "high", "critical"] | None = None
    status: Literal["investigating", "monitoring", "resolved"] | None = None
    incident_type: str | None = Field(default=None, max_length=64)
    resolved_at: datetime | None = None


class IncidentOut(ORMModel):
    id: UUID
    application_id: UUID
    trace_id: UUID | None = None
    title: str
    description: str | None = None
    severity: Literal["low", "medium", "high", "critical"]
    status: Literal["investigating", "monitoring", "resolved"]
    incident_type: str
    created_at: datetime
    resolved_at: datetime | None = None


class DiagnosisCreate(ORMModel):
    incident_id: UUID
    diagnosis_type: str = Field(min_length=1, max_length=64)
    summary: str = Field(min_length=1)
    recommendations: list[Any] = Field(default_factory=list)
    evidence: list[Any] = Field(default_factory=list)


class DiagnosisOut(ORMModel):
    id: UUID
    incident_id: UUID
    diagnosis_type: str
    summary: str
    recommendations: list[Any]
    evidence: list[Any]
    created_at: datetime


class Page(ORMModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
