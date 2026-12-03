from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import models
from backend.crud import get_or_404, page_query
from backend.database import get_db
from backend.schemas import DiagnosisCreate, DiagnosisOut, Page

router = APIRouter(tags=["diagnoses"])


@router.post("/diagnoses", response_model=DiagnosisOut, status_code=201)
def create_diagnosis(payload: DiagnosisCreate, db: Session = Depends(get_db)):
    get_or_404(db, models.Incident, payload.incident_id)
    diagnosis = models.Diagnosis(**payload.model_dump())
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)
    return diagnosis


@router.get("/diagnoses", response_model=Page)
def list_diagnoses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(models.Diagnosis).order_by(models.Diagnosis.created_at.desc())
    items, total = page_query(db, stmt, page, page_size)
    return Page(items=[DiagnosisOut.model_validate(item) for item in items], total=total, page=page, page_size=page_size)


@router.get("/diagnoses/{diagnosis_id}", response_model=DiagnosisOut)
def get_diagnosis(diagnosis_id: UUID, db: Session = Depends(get_db)):
    return get_or_404(db, models.Diagnosis, diagnosis_id)


@router.get("/incidents/{incident_id}/diagnoses", response_model=list[DiagnosisOut])
def list_incident_diagnoses(incident_id: UUID, db: Session = Depends(get_db)):
    get_or_404(db, models.Incident, incident_id)
    stmt = select(models.Diagnosis).where(models.Diagnosis.incident_id == incident_id).order_by(models.Diagnosis.created_at.desc())
    return list(db.scalars(stmt))
