from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, page_query, require_application, validate_time_range
from backend.database import get_db
from backend.schemas import Page, TraceCreate, TraceOut

router = APIRouter(tags=["traces"])


def trace_with_application(trace: models.Trace, application_name: str) -> TraceOut:
    return TraceOut.model_validate(trace).model_copy(update={
        "application_name": application_name,
        "total_tokens": trace.prompt_tokens + trace.completion_tokens,
    })


@router.post("/traces", response_model=TraceOut, status_code=201)
def create_trace(payload: TraceCreate, db: Session = Depends(get_db)):
    application = require_application(db, payload.application_id)
    trace = models.Trace(**payload.model_dump(exclude={"metadata"}), metadata_=payload.metadata)
    db.add(trace)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="trace_id already exists") from exc
    db.refresh(trace)
    return trace_with_application(trace, application.name)


@router.get("/traces", response_model=Page)
def list_traces(
    application_id: UUID | None = None,
    trace_status: Literal["success", "error", "running"] | None = Query(default=None, alias="status"),
    start_from: datetime | None = Query(default=None, alias="from"),
    start_to: datetime | None = Query(default=None, alias="to"),
    q: str | None = Query(default=None, min_length=1, max_length=255),
    sort: Literal["start_time", "duration"] = "start_time",
    order: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    validate_time_range(start_from, start_to)
    stmt = select(models.Trace, models.Application.name.label("application_name")).join(
        models.Application, models.Application.id == models.Trace.application_id
    )
    if application_id:
        stmt = stmt.where(models.Trace.application_id == application_id)
    if trace_status:
        stmt = stmt.where(models.Trace.status == trace_status)
    if start_from:
        stmt = stmt.where(models.Trace.start_time >= start_from)
    if start_to:
        stmt = stmt.where(models.Trace.start_time <= start_to)
    if q:
        stmt = stmt.where(models.Trace.trace_id.ilike(f"%{q}%") | models.Trace.name.ilike(f"%{q}%"))
    sort_column = models.Trace.duration if sort == "duration" else models.Trace.start_time
    ordered_column = sort_column.asc().nulls_last() if order == "asc" else sort_column.desc().nulls_last()
    stmt = stmt.order_by(ordered_column, models.Trace.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(
        items=[trace_with_application(trace, application_name) for trace, application_name in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/traces/{trace_id}", response_model=TraceOut)
def get_trace(trace_id: UUID, db: Session = Depends(get_db)):
    row = db.execute(
        select(models.Trace, models.Application.name)
        .join(models.Application, models.Application.id == models.Trace.application_id)
        .where(models.Trace.id == trace_id)
    ).one_or_none()
    if row is None:
        get_or_404(db, models.Trace, trace_id)
    return trace_with_application(*row)


@router.get("/applications/{application_id}/traces", response_model=Page)
def list_application_traces(
    application_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    application = require_application(db, application_id)
    stmt = select(models.Trace).where(models.Trace.application_id == application_id).order_by(models.Trace.start_time.desc())
    items, total = page_query(db, stmt, page, page_size)
    return Page(
        items=[trace_with_application(trace, application.name) for trace in items],
        total=total,
        page=page,
        page_size=page_size,
    )
