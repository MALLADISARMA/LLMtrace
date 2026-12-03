from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, page_query, require_application
from backend.database import get_db
from backend.schemas import Page, TraceCreate, TraceOut

router = APIRouter(tags=["traces"])


@router.post("/traces", response_model=TraceOut, status_code=status.HTTP_201_CREATED)
def create_trace(payload: TraceCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    trace = models.Trace(**payload.model_dump(exclude={"metadata"}), metadata_=payload.metadata)
    db.add(trace)
    db.commit()
    db.refresh(trace)
    return trace


@router.get("/traces", response_model=Page)
def list_traces(
    application_id: UUID | None = None,
    trace_status: str | None = Query(default=None, alias="status"),
    start_from: datetime | None = Query(default=None, alias="from"),
    start_to: datetime | None = Query(default=None, alias="to"),
    sort: str = "start_time",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Trace)
    if application_id:
        stmt = stmt.where(models.Trace.application_id == application_id)
    if trace_status:
        stmt = stmt.where(models.Trace.status == trace_status)
    if start_from:
        stmt = stmt.where(models.Trace.start_time >= start_from)
    if start_to:
        stmt = stmt.where(models.Trace.start_time <= start_to)
    sort_column = models.Trace.duration if sort == "duration" else models.Trace.start_time
    stmt = stmt.order_by(sort_column.desc())
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[TraceOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/traces/{trace_id}", response_model=TraceOut)
def get_trace(trace_id: UUID, db: Session = Depends(get_db)):
    return get_or_404(db, models.Trace, trace_id)


@router.get("/applications/{application_id}/traces", response_model=Page)
def list_application_traces(
    application_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    require_application(db, application_id)
    stmt = select(models.Trace).where(models.Trace.application_id == application_id).order_by(models.Trace.start_time.desc())
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[TraceOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)
