from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404
from backend.database import get_db
from backend.schemas import SpanCreate, SpanOut

router = APIRouter(tags=["spans"])


@router.post("/traces/{trace_id}/spans", response_model=SpanOut, status_code=status.HTTP_201_CREATED)
def create_span(trace_id: UUID, payload: SpanCreate, db: Session = Depends(get_db)):
    trace = get_or_404(db, models.Trace, trace_id)
    if payload.parent_span_id:
        parent = get_or_404(db, models.Span, payload.parent_span_id)
        if parent.trace_id != trace.id:
            raise HTTPException(status_code=400, detail="Parent span belongs to another trace")
    span = models.Span(**payload.model_dump(exclude={"metadata"}), trace_id=trace.id, metadata_=payload.metadata)
    db.add(span)
    db.commit()
    db.refresh(span)
    return span


@router.get("/traces/{trace_id}/spans", response_model=list[SpanOut])
def list_spans(trace_id: UUID, db: Session = Depends(get_db)):
    trace = get_or_404(db, models.Trace, trace_id)
    stmt = select(models.Span).where(models.Span.trace_id == trace.id).order_by(models.Span.start_time)
    return list(db.scalars(stmt))
