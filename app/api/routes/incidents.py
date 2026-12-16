
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.incident import Incident
from app.schemas.incident import IncidentResponse

router = APIRouter()


@router.get("/", response_model=list[IncidentResponse])
def get_incidents(db: Session = Depends(get_db)):
    return db.query(Incident).order_by(
        Incident.started_at.desc()
    ).all()


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.get(Incident, incident_id)

    if incident is None:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident
