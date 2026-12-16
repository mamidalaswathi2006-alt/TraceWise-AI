
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.metric import ServiceMetric
from app.models.service import Service
from app.monitoring.anomaly_detector import detect_anomalies

router = APIRouter()


@router.get("/")
def get_anomalies(
    service_id: int,
    db: Session = Depends(get_db)
):
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    metrics = db.query(ServiceMetric).filter(
        ServiceMetric.service_id == service_id
    ).order_by(
        ServiceMetric.checked_at.asc()
    ).limit(1000).all()

    if len(metrics) < 20:
        raise HTTPException(
            status_code=400,
            detail="Collect at least 20 metric records first."
        )

    response_times = [
        metric.response_time_ms for metric in metrics
    ]

    anomalies = detect_anomalies(response_times)

    results = []

    for metric, is_anomaly in zip(metrics, anomalies):
        results.append({
            "metric_id": metric.id,
            "service_name": metric.service_name,
            "status": metric.status,
            "response_time_ms": metric.response_time_ms,
            "checked_at": metric.checked_at,
            "is_anomaly": bool(is_anomaly)
        })

    anomaly_count = sum(
        1 for item in results if item["is_anomaly"]
    )

    return {
        "service_id": int(service_id),
        "total_records": len(results),
        "anomaly_count": int(anomaly_count),
        "results": results
    }
