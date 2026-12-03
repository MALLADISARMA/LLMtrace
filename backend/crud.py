from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models


T = TypeVar("T")


def get_or_404(db: Session, model: type[T], id: UUID) -> T:
    obj = db.get(model, id)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{model.__name__} not found")
    return obj


def page_query(db: Session, stmt, page: int, page_size: int) -> tuple[list[Any], int]:
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.scalar(count_stmt) or 0
    items = list(db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def require_application(db: Session, application_id: UUID) -> models.Application:
    return get_or_404(db, models.Application, application_id)
