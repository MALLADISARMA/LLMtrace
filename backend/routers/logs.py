from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import require_application, require_trace_for_application, validate_time_range
from backend.database import get_db
from backend.schemas import LogCreate, LogOut, Page

router = APIRouter(prefix="/logs", tags=["logs"])


@router.post("", response_model=LogOut, status_code=201)
def create_log(payload: LogCreate, db: Session = Depends(get_db)):
    application = require_application(db, payload.application_id)
    require_trace_for_application(db, payload.trace_id, payload.application_id)
    log = models.Log(**payload.model_dump(exclude={"metadata", "timestamp"}), metadata_=payload.metadata)
    if payload.timestamp:
        log.timestamp = payload.timestamp
    db.add(log)
    db.commit()
    db.refresh(log)
    return LogOut.model_validate(log).model_copy(update={"application_name": application.name, "metadata": log.metadata_})


@router.get("", response_model=Page)
def list_logs(
    application_id: UUID | None = None,
    trace_id: UUID | None = None,
    log_level: Literal["DEBUG", "INFO", "WARN", "ERROR"] | None = Query(default=None, alias="level"),
    sort: Literal["timestamp", "level"] = "timestamp",
    order: Literal["asc", "desc"] = "desc",
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    q: str | None = Query(default=None, min_length=1, max_length=500),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    validate_time_range(from_, to)
    stmt = select(models.Log, models.Application.name).join(
        models.Application, models.Application.id == models.Log.application_id
    )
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
    if q:
        stmt = stmt.where(models.Log.message.ilike(f"%{q}%"))
    column = models.Log.timestamp if sort == "timestamp" else models.Log.log_level
    stmt = stmt.order_by(column.asc() if order == "asc" else column.desc(), models.Log.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(
        items=[
            LogOut.model_validate(log).model_copy(update={"application_name": name, "metadata": log.metadata_})
            for log, name in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
