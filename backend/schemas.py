from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @field_validator("*", mode="after")
    @classmethod
    def require_timezone_for_datetimes(cls, value):
        if isinstance(value, datetime) and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("timestamps must include a timezone")
        return value


class ApplicationCreate(ORMModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    framework: str | None = None
    environment: Literal["Production", "Staging", "Development"] = "Development"
    status: Literal["active", "inactive", "deprecated"] = "active"
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("metadata_", "metadata"))

    @field_validator("name")
    @classmethod
    def strip_application_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


class ApplicationUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    framework: str | None = None
    environment: Literal["Production", "Staging", "Development"] | None = None
    status: Literal["active", "inactive", "deprecated"] | None = None
    metadata: dict[str, Any] | None = None

    @field_validator("name")
    @classmethod
    def strip_application_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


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
    last_activity: datetime | None = None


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
    estimated_cost: float = Field(default=0, ge=0, allow_inf_nan=False)
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("metadata_", "metadata"))

    @field_validator("trace_id", "name")
    @classmethod
    def strip_trace_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be blank")
        return value

    @model_validator(mode="after")
    def validate_trace_values(self):
        if self.end_time is not None and self.end_time < self.start_time:
            raise ValueError("end_time must not be earlier than start_time")
        expected_total = self.prompt_tokens + self.completion_tokens
        if self.total_tokens not in (0, expected_total):
            raise ValueError("total_tokens must equal prompt_tokens + completion_tokens")
        if self.total_tokens == 0 and expected_total:
            self.total_tokens = expected_total
        return self


class TraceOut(ORMModel):
    id: UUID
    application_id: UUID
    application_name: str | None = None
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

    @field_validator("name", "span_type")
    @classmethod
    def strip_span_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be blank")
        return value

    @model_validator(mode="after")
    def validate_span_times(self):
        if self.end_time is not None and self.end_time < self.start_time:
            raise ValueError("end_time must not be earlier than start_time")
        return self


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
    trace_id: UUID | None = None
    event_type: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    severity: Literal["debug", "info", "warning", "error", "critical"] = "info"
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime | None = None

    @field_validator("event_type", "message")
    @classmethod
    def strip_event_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be blank")
        return value


class EventOut(ORMModel):
    id: UUID
    application_id: UUID
    trace_id: UUID | None = None
    application_name: str | None = None
    event_type: str
    message: str
    severity: Literal["debug", "info", "warning", "error", "critical"]
    timestamp: datetime
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("metadata_", "metadata"))


class LogCreate(ORMModel):
    application_id: UUID
    trace_id: UUID | None = None
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"] = "INFO"
    message: str = Field(min_length=1)
    source: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime | None = None

    @field_validator("message")
    @classmethod
    def strip_log_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be blank")
        return value


class LogOut(ORMModel):
    id: UUID
    application_id: UUID
    trace_id: UUID | None = None
    application_name: str | None = None
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"]
    message: str
    source: str | None = None
    timestamp: datetime
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias=AliasChoices("metadata_", "metadata"))


class MetricCreate(ORMModel):
    application_id: UUID
    metric_name: str = Field(min_length=1, max_length=255)
    metric_value: float = Field(allow_inf_nan=False)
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

    @field_validator("name")
    @classmethod
    def strip_test_run_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value

    @model_validator(mode="after")
    def validate_test_counts(self):
        if self.passed_tests + self.failed_tests > self.total_tests:
            raise ValueError("passed_tests + failed_tests cannot exceed total_tests")
        if self.completion_time is not None and self.completion_time < self.start_time:
            raise ValueError("completion_time must not be earlier than start_time")
        return self


class TestRunOut(ORMModel):
    __test__ = False
    id: UUID
    application_id: UUID
    application_name: str | None = None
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
    application_name: str | None = None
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
