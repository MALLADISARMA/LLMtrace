from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, require_application, validate_time_range
from backend.database import get_db
from backend.schemas import Page, TestRunCreate, TestRunOut

router = APIRouter(prefix="/test-runs", tags=["test-runs"])


def with_application(run: models.TestRun, name: str) -> TestRunOut:
    return TestRunOut.model_validate(run).model_copy(update={"application_name": name})


@router.post("", response_model=TestRunOut, status_code=201)
def create_test_run(payload: TestRunCreate, db: Session = Depends(get_db)):
    application = require_application(db, payload.application_id)
    test_run = models.TestRun(**payload.model_dump())
    db.add(test_run)
    db.commit()
    db.refresh(test_run)
    return with_application(test_run, application.name)


@router.get("", response_model=Page)
def list_test_runs(
    application_id: UUID | None = None,
    test_status: Literal["passed", "failed", "running"] | None = Query(default=None, alias="status"),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    validate_time_range(from_, to)
    stmt = select(models.TestRun, models.Application.name).join(
        models.Application, models.Application.id == models.TestRun.application_id
    )
    if application_id:
        stmt = stmt.where(models.TestRun.application_id == application_id)
    if test_status:
        stmt = stmt.where(models.TestRun.status == test_status)
    if from_:
        stmt = stmt.where(models.TestRun.start_time >= from_)
    if to:
        stmt = stmt.where(models.TestRun.start_time <= to)
    stmt = stmt.order_by(models.TestRun.start_time.desc(), models.TestRun.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=[with_application(run, name) for run, name in rows], total=total, page=page, page_size=page_size)


@router.get("/{test_run_id}", response_model=TestRunOut)
def get_test_run(test_run_id: UUID, db: Session = Depends(get_db)):
    row = db.execute(
        select(models.TestRun, models.Application.name)
        .join(models.Application, models.Application.id == models.TestRun.application_id)
        .where(models.TestRun.id == test_run_id)
    ).one_or_none()
    if row is None:
        get_or_404(db, models.TestRun, test_run_id)
    return with_application(*row)
