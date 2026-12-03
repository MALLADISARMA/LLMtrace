from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, page_query, require_application
from backend.database import get_db
from backend.schemas import IncidentCreate, IncidentOut, IncidentUpdate, Page

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    require_application(db, payload.application_id)
    incident = models.Incident(**payload.model_dump(exclude={"created_at", "resolved_at"}))
    if payload.created_at:
        incident.created_at = payload.created_at
    if payload.resolved_at:
        incident.resolved_at = payload.resolved_at
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("", response_model=Page)
def list_incidents(
    application_id: UUID | None = None,
    incident_status: str | None = Query(default=None, alias="status"),
    severity: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Incident).order_by(models.Incident.created_at.desc())
    if application_id:
        stmt = stmt.where(models.Incident.application_id == application_id)
    if incident_status:
        stmt = stmt.where(models.Incident.status == incident_status)
    if severity:
        stmt = stmt.where(models.Incident.severity == severity)
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[IncidentOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: UUID, db: Session = Depends(get_db)):
    return get_or_404(db, models.Incident, incident_id)


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: UUID, payload: IncidentUpdate, db: Session = Depends(get_db)):
    incident = get_or_404(db, models.Incident, incident_id)
    values = payload.model_dump(exclude_unset=True)
    for key, value in values.items():
        setattr(incident, key, value)
    if incident.status == "resolved" and incident.resolved_at is None:
        incident.resolved_at = datetime.now().astimezone()
    db.commit()
    db.refresh(incident)
    return incident
