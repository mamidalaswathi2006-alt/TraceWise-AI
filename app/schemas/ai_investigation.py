
from pydantic import BaseModel

from app.schemas.root_cause import RootCauseResponse


class AIInvestigationResponse(BaseModel):
    investigation: RootCauseResponse
    ai_report: str
    investigation_id: int
