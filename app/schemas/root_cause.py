from typing import Any

from pydantic import BaseModel


class InvestigatedService(BaseModel):
    id: int
    name: str


class SuspectedCause(BaseModel):
    service_id: int
    service_name: str
    incident_id: int | None
    evidence: list[str]
    confidence_score: int


class RootCauseResponse(BaseModel):
    investigated_service: InvestigatedService
    target_incident_id: int | None
    diagnosis: str
    confidence_score: int
    confidence_type: str
    suspected_causes: list[SuspectedCause]
    trace_analysis: dict[str, Any] | None = None