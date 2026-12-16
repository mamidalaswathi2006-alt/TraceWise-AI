
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.service import Service
from app.schemas.service import (
    ServiceCreate,
    ServiceUpdate,
    ServiceResponse
)

router = APIRouter()


# CREATE - Register a new service
@router.post("/", response_model=ServiceResponse, status_code=201)
def register_service(
    service: ServiceCreate,
    db: Session = Depends(get_db)
):
    new_service = Service(
        name=service.name,
        environment=service.environment,
        base_url=str(service.base_url)
    )

    db.add(new_service)
    db.commit()
    db.refresh(new_service)

    return new_service


# READ - Get all services
@router.get("/", response_model=list[ServiceResponse])
def get_services(db: Session = Depends(get_db)):
    return db.query(Service).all()


# READ - Get a service by ID
@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(
    service_id: int,
    db: Session = Depends(get_db)
):
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    return service


# UPDATE - Update an existing service
@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    updated_data: ServiceUpdate,
    db: Session = Depends(get_db)
):
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    service.name = updated_data.name
    service.environment = updated_data.environment
    service.base_url = str(updated_data.base_url)

    db.commit()
    db.refresh(service)

    return service


# DELETE - Delete a service
@router.delete("/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db)
):
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=404,
            detail="Service not found"
        )

    db.delete(service)
    db.commit()

    return {
        "message": "Service deleted successfully",
        "service_id": service_id
    }
