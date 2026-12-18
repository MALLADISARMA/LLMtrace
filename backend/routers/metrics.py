from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import page_query, require_application
from backend.database import get_db
from backend.schemas import MetricCreate, MetricOut, Page

router = APIRouter(prefix="/metrics", tags=["metrics"])


def validate_range(start: datetime | None, end: datetime | None) -> None:
    if any(value is not None and (value.tzinfo is None or value.utcoffset() is None) for value in (start, end)):
        raise HTTPException(status_code=422, detail="timestamps must include a timezone")
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="from must not be later than to")


@router.post("", response_model=MetricOut, status_code=201)
def create_metric(payload: MetricCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    values = payload.model_dump(exclude={"timestamp", "labels"})
    metric = models.Metric(
        **values,
        timestamp=payload.timestamp or datetime.now(timezone.utc),
        labels=payload.labels,
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    return metric


@router.get("", response_model=Page)
def list_metrics(
    application_id: UUID | None = None,
    metric_name: str | None = Query(default=None, min_length=1, max_length=255),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    sort: str = Query(default="timestamp", pattern="^(timestamp|metric_name|metric_value)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    validate_range(from_, to)
    stmt = select(models.Metric)
    if application_id:
        stmt = stmt.where(models.Metric.application_id == application_id)
    if metric_name:
        stmt = stmt.where(models.Metric.metric_name == metric_name)
    if from_:
        stmt = stmt.where(models.Metric.timestamp >= from_)
    if to:
        stmt = stmt.where(models.Metric.timestamp <= to)
    column = {
        "timestamp": models.Metric.timestamp,
        "metric_name": models.Metric.metric_name,
        "metric_value": models.Metric.metric_value,
    }[sort]
    stmt = stmt.order_by(column.asc() if order == "asc" else column.desc(), models.Metric.id)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[MetricOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/summary")
def metrics_summary(
    application_id: UUID | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    db: Session = Depends(get_db),
):
    validate_range(from_, to)
    filters = []
    if application_id:
        require_application(db, application_id)
        filters.append(models.Trace.application_id == application_id)
    if from_:
        filters.append(models.Trace.start_time >= from_)
    if to:
        filters.append(models.Trace.start_time <= to)

    summary_stmt = select(
        func.count(models.Trace.id),
        func.coalesce(func.avg(models.Trace.duration), 0),
        func.coalesce(func.sum(models.Trace.prompt_tokens), 0),
        func.coalesce(func.sum(models.Trace.completion_tokens), 0),
        func.coalesce(func.sum(models.Trace.prompt_tokens + models.Trace.completion_tokens), 0),
        func.coalesce(func.sum(models.Trace.estimated_cost), 0),
        func.count(models.Trace.id).filter(models.Trace.status == "error"),
        func.count(models.Trace.id).filter(models.Trace.status == "success"),
    ).where(*filters)
    total_traces, avg_latency, prompt_tokens, completion_tokens, total_tokens, estimated_cost, errors, successes = db.execute(summary_stmt).one()
    total_applications = 1 if application_id else (db.scalar(select(func.count(models.Application.id))) or 0)
    error_rate = (errors / total_traces * 100) if total_traces else 0

    bucket = "hour" if from_ and to and to - from_ <= timedelta(days=3) else "day"
    bucket_expr = func.date_trunc(bucket, models.Trace.start_time)
    trend_stmt = select(
        bucket_expr.label("bucket"),
        func.count(models.Trace.id),
        func.coalesce(func.avg(models.Trace.duration), 0),
        func.count(models.Trace.id).filter(models.Trace.status == "error"),
        func.coalesce(func.sum(models.Trace.prompt_tokens + models.Trace.completion_tokens), 0),
        func.coalesce(func.sum(models.Trace.estimated_cost), 0),
    ).where(*filters).group_by(bucket_expr).order_by(bucket_expr)
    trends = [
        {
            "time": point.isoformat(),
            "requests": int(requests),
            "latency": float(latency),
            "errors": int(error_count),
            "tokens": int(tokens),
            "estimated_cost": float(cost),
        }
        for point, requests, latency, error_count, tokens, cost in db.execute(trend_stmt).all()
    ]
    return {
        "total_applications": total_applications,
        "total_requests": int(total_traces),
        "total_traces": int(total_traces),
        "successful_requests": int(successes),
        "average_latency_ms": float(avg_latency),
        "total_errors": int(errors),
        "error_rate": float(error_rate),
        "total_tokens": int(total_tokens),
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "estimated_cost": float(estimated_cost),
        "estimated_cost_is_submitted": True,
        "bucket": bucket,
        "request_trends": trends,
    }
