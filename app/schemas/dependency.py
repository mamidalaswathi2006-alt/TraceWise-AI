
from pydantic import BaseModel, ConfigDict, model_validator


class DependencyCreate(BaseModel):
    caller_service_id: int
    dependency_service_id: int

    @model_validator(mode="after")
    def validate_services(self):
        if self.caller_service_id == self.dependency_service_id:
            raise ValueError(
                "A service cannot depend on itself."
            )
        return self


class DependencyResponse(BaseModel):
    id: int
    caller_service_id: int
    dependency_service_id: int

    model_config = ConfigDict(from_attributes=True)
