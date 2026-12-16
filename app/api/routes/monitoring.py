
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.service import Service
from app.models.incident import Incident
from app.monitoring.health_checker import check_service_health

router = APIRouter()


@router.get("/health")
def check_all_services(db: Session = Depends(get_db)):
    services = db.query(Service).all()
    results = []

    for service in services:
        health = check_service_health(service.base_url)

        incident = db.query(Incident).filter(
            Incident.service_id == service.id,
            Incident.status == "OPEN"
        ).first()

        if health["status"] == "DOWN":
            if incident is None:
                incident = Incident(
                    service_id=service.id,
                    service_name=service.name,
                    status="OPEN"
                )
                db.add(incident)

        elif incident is not None:
            incident.status = "RESOLVED"
            incident.resolved_at = datetime.now(timezone.utc)

        results.append({
            "service_id": service.id,
            "service_name": service.name,
            "status": health["status"],
            "status_code": health["status_code"],
            "incident_status": (
                incident.status if incident else "NONE"
            ),
            "incident_id": incident.id if incident else None
        })

    db.commit()

    return {
        "total_services": len(results),
        "services": results
    }
