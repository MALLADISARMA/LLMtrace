import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def aware_now() -> datetime:
    return datetime.now().astimezone()


class Application(Base):
    __tablename__ = "applications"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text())
    framework: Mapped[str | None] = mapped_column(String(255))
    environment: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    traces: Mapped[list["Trace"]] = relationship(back_populates="application", cascade="all")
    logs: Mapped[list["Log"]] = relationship(back_populates="application", cascade="all")
    events: Mapped[list["Event"]] = relationship(back_populates="application", cascade="all")
    metrics: Mapped[list["Metric"]] = relationship(back_populates="application", cascade="all")
    test_runs: Mapped[list["TestRun"]] = relationship(back_populates="application", cascade="all")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="application", cascade="all")


    __table_args__ = (
        UniqueConstraint("name", "environment", name="uq_application_name_environment"),
        CheckConstraint("status IN ('active','inactive','deprecated')", name="ck_application_status"),
        Index("ix_applications_environment_status", "environment", "status"),
    )


class Trace(Base):
    __tablename__ = "traces"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    trace_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration: Mapped[int | None] = mapped_column(Integer)
    model_name: Mapped[str | None] = mapped_column(String(255))
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost: Mapped[float] = mapped_column(Numeric(14, 8), default=0)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)

    application: Mapped[Application] = relationship(back_populates="traces")
    spans: Mapped[list["Span"]] = relationship(back_populates="trace", cascade="all, delete-orphan")
    logs: Mapped[list["Log"]] = relationship(back_populates="trace")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="trace")


    __table_args__ = (
        CheckConstraint("status IN ('success','error','running')", name="ck_trace_status"),
        Index("ix_traces_application_status", "application_id", "status"),
        Index("ix_traces_start_time", "start_time"),
        Index("ix_traces_app_start", "application_id", "start_time"),
    )


class Span(Base):
    __tablename__ = "spans"
    id: Mapped[uuid.UUID] = uuid_pk()
    trace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("traces.id", ondelete="CASCADE"), nullable=False)
    parent_span_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("spans.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    span_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration: Mapped[int | None] = mapped_column(Integer)
    input_data: Mapped[dict | None] = mapped_column(JSONB)
    output_data: Mapped[dict | None] = mapped_column(JSONB)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    trace: Mapped[Trace] = relationship(back_populates="spans")


    __table_args__ = (
        CheckConstraint("status IN ('success','error','running')", name="ck_span_status"),
        Index("ix_spans_trace_parent", "trace_id", "parent_span_id"),
    )


class Event(Base):
    __tablename__ = "events"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    trace_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("traces.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    application: Mapped[Application] = relationship(back_populates="events")
    trace: Mapped[Trace | None] = relationship()

    __table_args__ = (
        CheckConstraint("severity IN ('debug','info','warning','error','critical')", name="ck_event_severity"),
        Index("ix_events_app_timestamp", "application_id", "timestamp"),
        Index("ix_events_trace_id", "trace_id"),
    )


class Log(Base):
    __tablename__ = "logs"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    trace_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("traces.id", ondelete="SET NULL"))
    log_level: Mapped[str] = mapped_column(String(32), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str | None] = mapped_column(String(255))
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    application: Mapped[Application] = relationship(back_populates="logs")
    trace: Mapped[Trace | None] = relationship(back_populates="logs")

    __table_args__ = (
        CheckConstraint("log_level IN ('DEBUG','INFO','WARN','ERROR')", name="ck_log_level"),
        Index("ix_logs_app_timestamp", "application_id", "timestamp"),
        Index("ix_logs_trace_id", "trace_id"),
    )


class Metric(Base):
    __tablename__ = "metrics"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(255), nullable=False)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(64))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    labels: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    application: Mapped[Application] = relationship(back_populates="metrics")
    __table_args__ = (Index("ix_metrics_app_name_timestamp", "application_id", "metric_name", "timestamp"),)


class TestRun(Base):
    __tablename__ = "test_runs"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    total_tests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passed_tests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_tests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completion_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    application: Mapped[Application] = relationship(back_populates="test_runs")
    __table_args__ = (
        CheckConstraint("status IN ('passed','failed','running')", name="ck_test_run_status"),
        Index("ix_test_runs_app_status", "application_id", "status"),
    )


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[uuid.UUID] = uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    trace_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("traces.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="investigating")
    incident_type: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    application: Mapped[Application] = relationship(back_populates="incidents")
    trace: Mapped[Trace | None] = relationship(back_populates="incidents")
    diagnoses: Mapped[list["Diagnosis"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    __table_args__ = (
        CheckConstraint("severity IN ('low','medium','high','critical')", name="ck_incident_severity"),
        CheckConstraint("status IN ('investigating','monitoring','resolved')", name="ck_incident_status"),
        Index("ix_incidents_app_status", "application_id", "status"),
        Index("ix_incidents_trace_id", "trace_id"),
    )


class Diagnosis(Base):
    __tablename__ = "diagnoses"
    id: Mapped[uuid.UUID] = uuid_pk()
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    diagnosis_type: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    evidence: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    incident: Mapped[Incident] = relationship(back_populates="diagnoses")
