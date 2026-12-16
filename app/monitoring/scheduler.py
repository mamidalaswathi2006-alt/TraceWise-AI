
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timezone

from app.database.connection import SessionLocal
from app.models.service import Service
from app.models.incident import Incident
from app.models.metric import ServiceMetric
from app.monitoring.health_checker import check_service_health


def monitor_services():
    db = SessionLocal()

    try:
        services = db.query(Service).all()

        for service in services:
            health = check_service_health(service.base_url)

            # Save historical metrics
            metric = ServiceMetric(
                service_id=service.id,
                service_name=service.name,
                status=health["status"],
                status_code=health["status_code"],
                response_time_ms=health["response_time_ms"]
            )
            db.add(metric)

            # Check for an existing open incident
            incident = db.query(Incident).filter(
                Incident.service_id == service.id,
                Incident.status == "OPEN"
            ).first()

            # Create incident if service is DOWN
            if health["status"] == "DOWN" and incident is None:
                incident = Incident(
                    service_id=service.id,
                    service_name=service.name,
                    status="OPEN"
                )
                db.add(incident)
                print(f"INCIDENT CREATED: {service.name}")

            # Resolve incident if service is UP
            elif health["status"] == "UP" and incident is not None:
                incident.status = "RESOLVED"
                incident.resolved_at = datetime.now(timezone.utc)
                print(f"INCIDENT RESOLVED: {service.name}")

        db.commit()

    except Exception as error:
        db.rollback()
        print(f"Monitoring error: {error}")

    finally:
        db.close()


scheduler = BackgroundScheduler()

scheduler.add_job(
    monitor_services,
    trigger="interval",
    seconds=30,
    id="service_monitor",
    max_instances=1,
    coalesce=True
)
