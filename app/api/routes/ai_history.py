
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.ai_investigation import AIInvestigation
from app.models.service import Service

router = APIRouter()


@router.get("/{service_id}")
def get_investigation_history(
    service_id: int,
    db: Session = Depends(get_db)
):
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    reports = db.query(AIInvestigation).filter(
        AIInvestigation.service_id == service_id
    ).order_by(
        AIInvestigation.created_at.desc()
    ).all()

    return {
        "service_id": service_id,
        "service_name": service.name,
        "total_investigations": len(reports),
        "history": [
            {
                "id": item.id,
                "incident_id": item.incident_id,
                "ai_report": item.ai_report,
                "created_at": item.created_at
            }
            for item in reports
        ]
    }
