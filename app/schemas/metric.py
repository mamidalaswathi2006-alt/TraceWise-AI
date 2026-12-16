
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MetricResponse(BaseModel):
    id: int
    service_id: int
    service_name: str
    status: str
    status_code: int | None
    response_time_ms: float
    checked_at: datetime

    model_config = ConfigDict(from_attributes=True)
