from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import page_query, require_application
from backend.database import get_db
from backend.schemas import EventCreate, EventOut, Page

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    values = payload.model_dump(exclude={"metadata", "timestamp"})
    event = models.Event(**values, metadata_=payload.metadata)
    if payload.timestamp:
        event.timestamp = payload.timestamp
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=Page)
def list_events(
    application_id: UUID | None = None,
    severity: str | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Event).order_by(models.Event.timestamp.desc())
    if application_id:
        stmt = stmt.where(models.Event.application_id == application_id)
    if severity:
        stmt = stmt.where(models.Event.severity == severity)
    if from_:
        stmt = stmt.where(models.Event.timestamp >= from_)
    if to:
        stmt = stmt.where(models.Event.timestamp <= to)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[EventOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)
