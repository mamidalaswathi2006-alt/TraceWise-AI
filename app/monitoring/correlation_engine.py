
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.metric import ServiceMetric
from app.models.dependency import ServiceDependency
from app.models.service import Service


def correlate_service_failure(
    service_id: int,
    db: Session,
    correlation_window_seconds: int = 300
):
    service = db.get(Service, service_id)

    if service is None:
        return None

    # Find the latest open incident for the investigated service
    target_incident = db.query(Incident).filter(
        Incident.service_id == service_id,
        Incident.status == "OPEN"
    ).order_by(
        Incident.started_at.desc()
    ).first()

    if target_incident is None:
        return {
            "service_name": service.name,
            "message": "No open incident found for this service.",
            "correlated_services": []
        }

    # Find upstream dependencies
    dependencies = db.query(ServiceDependency).filter(
        ServiceDependency.caller_service_id == service_id
    ).all()

    correlated_services = []

    for dependency in dependencies:
        upstream = db.get(
            Service,
            dependency.dependency_service_id
        )

        if upstream is None:
            continue

        upstream_incident = db.query(Incident).filter(
            Incident.service_id == upstream.id,
            Incident.status == "OPEN"
        ).order_by(
            Incident.started_at.asc()
        ).first()

        if upstream_incident is None:
            continue

        time_difference = (
            target_incident.started_at -
            upstream_incident.started_at
        ).total_seconds()

        if 0 <= time_difference <= correlation_window_seconds:
            correlated_services.append({
                "service_id": upstream.id,
                "service_name": upstream.name,
                "upstream_incident_id": upstream_incident.id,
                "upstream_failure_time": (
                    upstream_incident.started_at.isoformat()
                ),
                "target_failure_time": (
                    target_incident.started_at.isoformat()
                ),
                "time_difference_seconds": time_difference,
                "correlation": "UPSTREAM_FAILED_FIRST"
            })

    return {
        "investigated_service": service.name,
        "correlation_window_seconds": correlation_window_seconds,
        "correlated_services": correlated_services
    }
