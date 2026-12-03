from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404
from backend.database import get_db
from backend.schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate, Page

router = APIRouter(prefix="/applications", tags=["applications"])


def application_summary_query():
    return (
        select(
            models.Application,
            func.count(models.Trace.id).label("request_count"),
            func.coalesce(func.avg(models.Trace.duration), 0).label("average_latency_ms"),
            func.count(models.Trace.id)
            .filter(models.Trace.status == "error")
            .label("error_count"),
        )
        .outerjoin(models.Trace, models.Trace.application_id == models.Application.id)
        .group_by(models.Application.id)
    )


def application_summary(app, request_count: int, average_latency_ms: float, error_count: int):
    return ApplicationOut.model_validate(app).model_copy(
        update={
            "request_count": request_count,
            "average_latency_ms": float(average_latency_ms),
            "error_rate": (error_count / request_count * 100) if request_count else 0,
        }
    )


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)):
    app = models.Application(**payload.model_dump(exclude={"metadata"}), metadata_=payload.metadata)
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@router.get("", response_model=Page)
def list_applications(
    application_status: str | None = Query(default=None, alias="status"),
    environment: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = application_summary_query()
    if application_status:
        stmt = stmt.where(models.Application.status == application_status)
    if environment:
        stmt = stmt.where(models.Application.environment == environment)
    stmt = stmt.order_by(models.Application.created_at.desc())
    count_stmt = select(func.count(models.Application.id))
    if application_status:
        count_stmt = count_stmt.where(models.Application.status == application_status)
    if environment:
        count_stmt = count_stmt.where(models.Application.environment == environment)
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    total = db.scalar(count_stmt) or 0
    items = [
        application_summary(app, request_count, average_latency_ms, error_count)
        for app, request_count, average_latency_ms, error_count in rows
    ]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(application_id: UUID, db: Session = Depends(get_db)):
    stmt = application_summary_query().where(models.Application.id == application_id)
    row = db.execute(stmt).one_or_none()
    if row is None:
        return get_or_404(db, models.Application, application_id)
    app, request_count, average_latency_ms, error_count = row
    return application_summary(app, request_count, average_latency_ms, error_count)


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(application_id: UUID, payload: ApplicationUpdate, db: Session = Depends(get_db)):
    app = get_or_404(db, models.Application, application_id)
    values = payload.model_dump(exclude_unset=True)
    metadata = values.pop("metadata", None)
    for key, value in values.items():
        setattr(app, key, value)
    if metadata is not None:
        app.metadata_ = metadata
    db.commit()
    db.refresh(app)
    return app


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(application_id: UUID, db: Session = Depends(get_db)):
    app = get_or_404(db, models.Application, application_id)
    db.delete(app)
    db.commit()
