
from pydantic import BaseModel, ConfigDict, HttpUrl


class ServiceCreate(BaseModel):
    name: str
    environment: str
    base_url: HttpUrl


class ServiceUpdate(BaseModel):
    name: str
    environment: str
    base_url: HttpUrl


class ServiceResponse(BaseModel):
    id: int
    name: str
    environment: str
    base_url: str

    model_config = ConfigDict(from_attributes=True)
