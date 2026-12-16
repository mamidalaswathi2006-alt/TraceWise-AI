
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.monitoring.correlation_engine import correlate_service_failure

router = APIRouter()


@router.get("/{service_id}")
def correlate_failure(
    service_id: int,
    db: Session = Depends(get_db)
):
    result = correlate_service_failure(service_id, db)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found."
        )

    return result
