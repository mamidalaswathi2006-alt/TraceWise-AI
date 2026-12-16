
import httpx

from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from app.monitoring.tracing import configure_tracing


app = FastAPI(
    title="TraceWise Order Service",
    description="Order Microservice integrated with User and Payment Services",
    version="2.0.0"
)

configure_tracing(app, "order-service")

USER_SERVICE_URL = "http://127.0.0.1:8003"
PAYMENT_SERVICE_URL = "http://127.0.0.1:8002"


@app.get("/")
def home():
    return {
        "service": "Order Service",
        "status": "Running",
        "dependencies": [
            "user-service",
            "payment-service"
        ]
    }


@app.get("/health/live")
def liveness_check():
    return {
        "service": "Order Service",
        "status": "Alive"
    }


@app.get("/health/ready")
def readiness_check():
    user_available = False
    payment_available = False

    try:
        user_response = httpx.get(
            f"{USER_SERVICE_URL}/health",
            timeout=2.0
        )
        user_available = user_response.is_success
    except httpx.RequestError:
        pass

    try:
        payment_response = httpx.get(
            f"{PAYMENT_SERVICE_URL}/health",
            timeout=2.0
        )
        payment_available = payment_response.is_success
    except httpx.RequestError:
        pass

    if user_available and payment_available:
        return {
            "service": "Order Service",
            "status": "Ready",
            "user_service": "Available",
            "payment_service": "Available"
        }

    return JSONResponse(
        status_code=503,
        content={
            "service": "Order Service",
            "status": "Not Ready",
            "user_service": (
                "Available" if user_available else "Unavailable"
            ),
            "payment_service": (
                "Available" if payment_available else "Unavailable"
            )
        }
    )


@app.get("/health")
def health_check():
    return readiness_check()


@app.post("/orders")
def create_order(
    user_id: int = Query(gt=0),
    amount: float = Query(gt=0),
    mode: Literal["normal", "slow", "error"] = "normal",
    delay_ms: int = Query(default=2000, ge=100, le=10000)
):
    # STEP 1: Validate user with User Service.
    try:
        user_response = httpx.get(
            f"{USER_SERVICE_URL}/users/{user_id}",
            timeout=3.0
        )

        if user_response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Cannot create order: User does not exist"
            )

        user_response.raise_for_status()
        user_data = user_response.json()

    except HTTPException:
        raise

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="User Service is unavailable"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=503,
            detail="User Service returned an error"
        )

    # STEP 2: Process payment only after user validation.
    try:
        payment_response = httpx.post(
            f"{PAYMENT_SERVICE_URL}/payments",
            params={
                "amount": amount,
                "mode": mode,
                "delay_ms": delay_ms
            },
            timeout=15.0
        )

        payment_response.raise_for_status()
        payment_data = payment_response.json()

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Payment Service is unavailable"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Payment Service returned an error"
        )

    # STEP 3: Return combined order and payment information.
    return {
        "message": "Order created successfully",
        "order": {
            "user_id": user_data["id"],
            "user_name": user_data["full_name"],
            "user_email": user_data["email"],
            "amount": amount
        },
        "payment": payment_data,
        "status": "SUCCESS"
    }
