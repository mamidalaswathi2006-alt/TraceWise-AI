
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IncidentResponse(BaseModel):
    id: int
    service_id: int
    service_name: str
    status: str
    started_at: datetime
    resolved_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
