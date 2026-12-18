from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import require_application, require_trace_for_application, validate_time_range
from backend.database import get_db
from backend.schemas import EventCreate, EventOut, Page

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    application = require_application(db, payload.application_id)
    require_trace_for_application(db, payload.trace_id, payload.application_id)
    values = payload.model_dump(exclude={"metadata", "timestamp"})
    event = models.Event(**values, metadata_=payload.metadata)
    if payload.timestamp:
        event.timestamp = payload.timestamp
    db.add(event)
    db.commit()
    db.refresh(event)
    return EventOut.model_validate(event).model_copy(update={"application_name": application.name, "metadata": event.metadata_})


@router.get("", response_model=Page)
def list_events(
    application_id: UUID | None = None,
    trace_id: UUID | None = None,
    severity: Literal["debug", "info", "warning", "error", "critical"] | None = None,
    event_type: str | None = Query(default=None, min_length=1, max_length=255),
    sort: Literal["timestamp", "severity", "event_type"] = "timestamp",
    order: Literal["asc", "desc"] = "desc",
    q: str | None = Query(default=None, min_length=1, max_length=500),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    validate_time_range(from_, to)
    stmt = select(models.Event, models.Application.name).join(
        models.Application, models.Application.id == models.Event.application_id
    )
    if application_id:
        stmt = stmt.where(models.Event.application_id == application_id)
    if trace_id:
        stmt = stmt.where(models.Event.trace_id == trace_id)
    if severity:
        stmt = stmt.where(models.Event.severity == severity)
    if event_type:
        stmt = stmt.where(models.Event.event_type == event_type)
    if q:
        stmt = stmt.where(models.Event.message.ilike(f"%{q}%") | models.Event.event_type.ilike(f"%{q}%"))
    if from_:
        stmt = stmt.where(models.Event.timestamp >= from_)
    if to:
        stmt = stmt.where(models.Event.timestamp <= to)
    column = {
        "timestamp": models.Event.timestamp,
        "severity": models.Event.severity,
        "event_type": models.Event.event_type,
    }[sort]
    stmt = stmt.order_by(column.asc() if order == "asc" else column.desc(), models.Event.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(
        items=[
            EventOut.model_validate(event).model_copy(update={"application_name": name, "metadata": event.metadata_})
            for event, name in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
