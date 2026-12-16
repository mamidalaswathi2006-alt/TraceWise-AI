
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db

from app.monitoring.root_cause_analyzer import (
    analyze_root_cause,
)

from app.monitoring.ai_investigator import (
    generate_incident_report,
)

from app.schemas.root_cause import RootCauseResponse
from app.schemas.ai_investigation import AIInvestigationResponse


router = APIRouter()


# Python-based Root Cause Analysis
@router.get(
    "/{service_id}",
    response_model=RootCauseResponse,
)
def investigate_service(
    service_id: int,
    trace_id: str | None = None,
    db: Session = Depends(get_db),
):
    result = analyze_root_cause(
        service_id,
        db,
        trace_id=trace_id,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found.",
        )

    return result


# Gemini AI Incident Investigation
@router.get(
    "/{service_id}/investigation",
    response_model=AIInvestigationResponse,
)
def investigate_incident(
    service_id: int,
    trace_id: str | None = None,
    db: Session = Depends(get_db),
):
    try:
        result = generate_incident_report(
            service_id,
            db,
            trace_id=trace_id,
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Service not found.",
            )

        return result

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error
