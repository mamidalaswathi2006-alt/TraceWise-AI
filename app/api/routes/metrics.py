
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.metric import ServiceMetric
from app.models.service import Service
from app.schemas.metric import MetricResponse

router = APIRouter()


@router.get("/", response_model=list[MetricResponse])
def get_metrics(
    service_id: int | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    query = db.query(ServiceMetric)

    if service_id is not None:
        service = db.get(Service, service_id)

        if service is None:
            raise HTTPException(
                status_code=404,
                detail="Service not found"
            )

        query = query.filter(
            ServiceMetric.service_id == service_id
        )

    return query.order_by(
        ServiceMetric.checked_at.desc()
    ).limit(limit).all()
