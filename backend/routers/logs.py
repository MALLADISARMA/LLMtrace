from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import page_query, require_application
from backend.database import get_db
from backend.schemas import LogCreate, LogOut, Page

router = APIRouter(prefix="/logs", tags=["logs"])


@router.post("", response_model=LogOut, status_code=201)
def create_log(payload: LogCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    log = models.Log(**payload.model_dump(exclude={"metadata", "timestamp"}), metadata_=payload.metadata)
    if payload.timestamp:
        log.timestamp = payload.timestamp
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@router.get("", response_model=Page)
def list_logs(
    application_id: UUID | None = None,
    trace_id: UUID | None = None,
    log_level: str | None = Query(default=None, alias="level"),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Log).order_by(models.Log.timestamp.desc())
    if application_id:
        stmt = stmt.where(models.Log.application_id == application_id)
    if trace_id:
        stmt = stmt.where(models.Log.trace_id == trace_id)
    if log_level:
        stmt = stmt.where(models.Log.log_level == log_level)
    if from_:
        stmt = stmt.where(models.Log.timestamp >= from_)
    if to:
        stmt = stmt.where(models.Log.timestamp <= to)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[LogOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)
