from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import page_query, require_application
from backend.database import get_db
from backend.schemas import MetricCreate, MetricOut, Page

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.post("", response_model=MetricOut, status_code=201)
def create_metric(payload: MetricCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    metric = models.Metric(**payload.model_dump(exclude={"timestamp", "labels"}), timestamp=payload.timestamp or datetime.now().astimezone(), labels=payload.labels)
    db.add(metric)
    db.commit()
    db.refresh(metric)
    return metric


@router.get("", response_model=Page)
def list_metrics(
    application_id: UUID | None = None,
    metric_name: str | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Metric).order_by(models.Metric.timestamp.desc())
    if application_id:
        stmt = stmt.where(models.Metric.application_id == application_id)
    if metric_name:
        stmt = stmt.where(models.Metric.metric_name == metric_name)
    if from_:
        stmt = stmt.where(models.Metric.timestamp >= from_)
    if to:
        stmt = stmt.where(models.Metric.timestamp <= to)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[MetricOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/summary")
def metrics_summary(
    application_id: UUID | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    db: Session = Depends(get_db),
):
    trace_stmt = select(
        func.count(models.Trace.id),
        func.coalesce(func.avg(models.Trace.duration), 0),
        func.coalesce(func.sum(models.Trace.prompt_tokens), 0),
        func.coalesce(func.sum(models.Trace.completion_tokens), 0),
        func.coalesce(func.sum(models.Trace.total_tokens), 0),
        func.coalesce(func.sum(models.Trace.estimated_cost), 0),
        func.count(models.Trace.id).filter(models.Trace.status == "error"),
    )
    if application_id:
        trace_stmt = trace_stmt.where(models.Trace.application_id == application_id)
    if from_:
        trace_stmt = trace_stmt.where(models.Trace.start_time >= from_)
    if to:
        trace_stmt = trace_stmt.where(models.Trace.start_time <= to)
    row = db.execute(trace_stmt).one()
    total_traces, avg_latency, prompt_tokens, completion_tokens, total_tokens, estimated_cost, total_errors = row
    total_requests = total_traces
    error_rate = (total_errors / total_traces * 100) if total_traces else 0

    app_stmt = select(func.count(models.Application.id))
    if application_id:
        app_stmt = app_stmt.where(models.Application.id == application_id)
    total_applications = db.scalar(app_stmt) or 0

    hour_bucket = func.date_trunc("hour", models.Trace.start_time)
    trend_stmt = select(
        hour_bucket.label("hour"),
        func.count(models.Trace.id),
        func.coalesce(func.avg(models.Trace.duration), 0),
        func.count(models.Trace.id).filter(models.Trace.status == "error"),
    )
    if application_id:
        trend_stmt = trend_stmt.where(models.Trace.application_id == application_id)
    if from_:
        trend_stmt = trend_stmt.where(models.Trace.start_time >= from_)
    if to:
        trend_stmt = trend_stmt.where(models.Trace.start_time <= to)
    trend_stmt = trend_stmt.group_by(hour_bucket).order_by(hour_bucket)
    trends = [
        {"time": hour.isoformat(), "requests": requests, "latency": float(latency), "errors": errors}
        for hour, requests, latency, errors in db.execute(trend_stmt).all()
    ]

    return {
        "total_applications": total_applications,
        "total_requests": total_requests,
        "total_traces": total_traces,
        "average_latency_ms": float(avg_latency),
        "total_errors": total_errors,
        "error_rate": float(error_rate),
        "total_tokens": total_tokens,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "estimated_cost": float(estimated_cost),
        "request_trends": trends,
    }
