
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.service import Service
from app.models.dependency import ServiceDependency
from app.schemas.dependency import (
    DependencyCreate,
    DependencyResponse
)

router = APIRouter()


@router.post("/", response_model=DependencyResponse, status_code=201)
def create_dependency(
    data: DependencyCreate,
    db: Session = Depends(get_db)
):
    caller = db.get(Service, data.caller_service_id)
    dependency = db.get(Service, data.dependency_service_id)

    if caller is None or dependency is None:
        raise HTTPException(
            status_code=404,
            detail="One or both services were not found."
        )

    existing = db.query(ServiceDependency).filter(
        ServiceDependency.caller_service_id == data.caller_service_id,
        ServiceDependency.dependency_service_id == data.dependency_service_id
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This dependency already exists."
        )

    new_dependency = ServiceDependency(
        caller_service_id=data.caller_service_id,
        dependency_service_id=data.dependency_service_id
    )

    db.add(new_dependency)
    db.commit()
    db.refresh(new_dependency)

    return new_dependency


@router.get("/", response_model=list[DependencyResponse])
def get_dependencies(db: Session = Depends(get_db)):
    return db.query(ServiceDependency).all()
