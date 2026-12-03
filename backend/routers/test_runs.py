from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, page_query, require_application
from backend.database import get_db
from backend.schemas import Page, TestRunCreate, TestRunOut

router = APIRouter(prefix="/test-runs", tags=["test-runs"])


@router.post("", response_model=TestRunOut, status_code=201)
def create_test_run(payload: TestRunCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    test_run = models.TestRun(**payload.model_dump(exclude={"summary"}), summary=payload.summary)
    db.add(test_run)
    db.commit()
    db.refresh(test_run)
    return test_run


@router.get("", response_model=Page)
def list_test_runs(
    application_id: UUID | None = None,
    test_status: str | None = Query(default=None, alias="status"),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.TestRun).order_by(models.TestRun.start_time.desc())
    if application_id:
        stmt = stmt.where(models.TestRun.application_id == application_id)
    if test_status:
        stmt = stmt.where(models.TestRun.status == test_status)
    if from_:
        stmt = stmt.where(models.TestRun.start_time >= from_)
    if to:
        stmt = stmt.where(models.TestRun.start_time <= to)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[TestRunOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/{test_run_id}", response_model=TestRunOut)
def get_test_run(test_run_id: UUID, db: Session = Depends(get_db)):
    return get_or_404(db, models.TestRun, test_run_id)
