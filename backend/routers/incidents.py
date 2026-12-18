from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, require_application, require_trace_for_application
from backend.database import get_db
from backend.schemas import IncidentCreate, IncidentOut, IncidentUpdate, Page

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    application = require_application(db, payload.application_id)
    require_trace_for_application(db, payload.trace_id, payload.application_id)
    incident = models.Incident(**payload.model_dump(exclude={"created_at", "resolved_at"}))
    if payload.created_at:
        incident.created_at = payload.created_at
    if incident.status == "resolved":
        incident.resolved_at = payload.resolved_at or datetime.now().astimezone()
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return IncidentOut.model_validate(incident).model_copy(update={"application_name": application.name})


@router.get("", response_model=Page)
def list_incidents(
    application_id: UUID | None = None,
    incident_status: Literal["investigating", "monitoring", "resolved"] | None = Query(default=None, alias="status"),
    severity: Literal["low", "medium", "high", "critical"] | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Incident, models.Application.name).join(
        models.Application, models.Application.id == models.Incident.application_id
    )
    if application_id:
        stmt = stmt.where(models.Incident.application_id == application_id)
    if incident_status:
        stmt = stmt.where(models.Incident.status == incident_status)
    if severity:
        stmt = stmt.where(models.Incident.severity == severity)
    stmt = stmt.order_by(models.Incident.created_at.desc(), models.Incident.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [IncidentOut.model_validate(item).model_copy(update={"application_name": name}) for item, name in rows]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: UUID, db: Session = Depends(get_db)):
    row = db.execute(
        select(models.Incident, models.Application.name)
        .join(models.Application, models.Application.id == models.Incident.application_id)
        .where(models.Incident.id == incident_id)
    ).one_or_none()
    if row is None:
        return get_or_404(db, models.Incident, incident_id)
    incident, name = row
    return IncidentOut.model_validate(incident).model_copy(update={"application_name": name})


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: UUID, payload: IncidentUpdate, db: Session = Depends(get_db)):
    incident = get_or_404(db, models.Incident, incident_id)
    previous_status = incident.status
    values = payload.model_dump(exclude_unset=True)
    for key, value in values.items():
        setattr(incident, key, value)
    if "status" in values:
        if incident.status == "resolved":
            if values.get("resolved_at") is not None:
                incident.resolved_at = values["resolved_at"]
            elif previous_status != "resolved" or incident.resolved_at is None:
                incident.resolved_at = datetime.now().astimezone()
        else:
            incident.resolved_at = None
    if "resolved_at" in values and values["resolved_at"] is not None and incident.status == "resolved":
        incident.resolved_at = values["resolved_at"]
    db.commit()
    db.refresh(incident)
    return get_incident(incident_id, db)
