
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.dependencies import get_db
from app.models.user import User
from app.monitoring.tracing import configure_tracing


app = FastAPI(
    title="TraceWise User Service",
    description="User Registration and Management Microservice",
    version="1.0.0"
)

configure_tracing(app, "user-service")


# Request schema
class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=255)


# Response schema
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    created_at: datetime


@app.get("/")
def home():
    return {
        "service": "User Service",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "service": "User Service",
        "status": "Healthy"
    }


# Register a new user
@app.post(
    "/users",
    response_model=UserResponse,
    status_code=201
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    new_user = User(
        full_name=user_data.full_name.strip(),
        email=user_data.email.strip().lower()
    )

    if not new_user.full_name:
        raise HTTPException(
            status_code=422,
            detail="Full name cannot be empty"
        )

    db.add(new_user)

    try:
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="A user with this email already exists"
        )

    return new_user


# Retrieve a user by ID
@app.get(
    "/users/{user_id}",
    response_model=UserResponse
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# Retrieve all registered users
@app.get(
    "/users",
    response_model=list[UserResponse]
)
def get_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    users = (
        db.query(User)
        .order_by(User.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return users
