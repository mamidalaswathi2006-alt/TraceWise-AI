import os
import logging
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.order import Order
from app.models.user import User
from app.monitoring.tracing import configure_tracing


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("tracewise.order_service")


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="TraceWise Order Service",
    description="Order Service integrated with User and Payment Services",
    version="3.2.0",
)

configure_tracing(app, "order-service")

USER_SERVICE_URL = os.getenv(
    "USER_SERVICE_URL",
    "http://127.0.0.1:8003"
).rstrip("/")

PAYMENT_SERVICE_URL = os.getenv(
    "PAYMENT_SERVICE_URL",
    "http://127.0.0.1:8002"
).rstrip("/")

# --------------------------------------------------
# DATABASE HELPER
# --------------------------------------------------

def save_order(
    db: Session,
    user_id: int,
    amount: float,
    order_status: str,
    payment_status: str,
    payment_message: str,
) -> Order:
    """
    Save an order and return the committed database record.
    Roll back and log the complete exception if persistence fails.
    """

    try:
        new_order = Order(
            user_id=user_id,
            amount=amount,
            order_status=order_status,
            payment_status=payment_status,
            payment_message=payment_message,
        )

        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        logger.info(
            "Order saved successfully. order_id=%s user_id=%s status=%s payment_status=%s",
            new_order.id,
            user_id,
            order_status,
            payment_status,
        )

        return new_order

    except Exception:
        db.rollback()

        logger.exception(
            "DATABASE ERROR: Failed to save order. "
            "user_id=%s order_status=%s payment_status=%s",
            user_id,
            order_status,
            payment_status,
        )

        raise HTTPException(
            status_code=500,
            detail="Order could not be saved. Check the Order Service terminal.",
        )


# --------------------------------------------------
# RESPONSE HELPER
# --------------------------------------------------

def build_order_response(order: Order) -> dict:
    """Build a consistent response from a persisted order."""

    return {
        "id": order.id,
        "user_id": order.user_id,
        "amount": order.amount,
        "order_status": order.order_status,
        "payment_status": order.payment_status,
        "payment_message": order.payment_message,
        "created_at": order.created_at,
    }


def payment_failure_response(
    order: Order,
    message: str,
    http_status: int,
) -> JSONResponse:
    """Return structured failure information for a persisted order."""

    return JSONResponse(
        status_code=http_status,
        content=jsonable_encoder({
            "message": message,
            "order_id": order.id,
            "order": build_order_response(order),
            "payment": {
                "status": order.payment_status,
                "message": order.payment_message,
            },
            "status": order.order_status,
        }),
    )


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "service": "Order Service",
        "status": "Running",
        "version": "3.2.0",
        "dependencies": [
            "user-service",
            "payment-service",
            "postgresql",
        ],
    }


# --------------------------------------------------
# HEALTH CHECKS
# --------------------------------------------------

@app.get("/health/live")
def liveness_check():
    return {
        "service": "Order Service",
        "status": "Alive",
    }


@app.get("/health/ready")
def readiness_check():
    user_available = False
    payment_available = False

    try:
        response = httpx.get(
            f"{USER_SERVICE_URL}/health",
            timeout=2.0,
        )
        user_available = response.is_success

    except httpx.RequestError:
        logger.warning("User Service health check failed.")

    try:
        response = httpx.get(
            f"{PAYMENT_SERVICE_URL}/health",
            timeout=2.0,
        )
        payment_available = response.is_success

    except httpx.RequestError:
        logger.warning("Payment Service health check failed.")

    if user_available and payment_available:
        return {
            "service": "Order Service",
            "status": "Ready",
            "user_service": "Available",
            "payment_service": "Available",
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
            ),
        },
    )


@app.get("/health")
def health_check():
    return readiness_check()


# --------------------------------------------------
# CREATE ORDER
# --------------------------------------------------

@app.post("/orders")
def create_order(
    user_id: int = Query(gt=0),
    amount: float = Query(gt=0),
    mode: Literal["normal", "slow", "error"] = "normal",
    delay_ms: int = Query(default=2000, ge=100, le=10000),
    db: Session = Depends(get_db),
):

    # STEP 1: VALIDATE USER

    try:
        user_response = httpx.get(
            f"{USER_SERVICE_URL}/users/{user_id}",
            timeout=3.0,
        )

        if user_response.status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="Cannot create order: User does not exist",
            )

        user_response.raise_for_status()
        user_data = user_response.json()

    except HTTPException:
        raise

    except httpx.RequestError:
        logger.exception("User Service request failed.")

        raise HTTPException(
            status_code=503,
            detail="User Service is unavailable",
        )

    except httpx.HTTPStatusError:
        logger.exception("User Service returned an HTTP error.")

        raise HTTPException(
            status_code=502,
            detail="User Service returned an error",
        )

    # STEP 2: PROCESS PAYMENT

    try:
        payment_response = httpx.post(
            f"{PAYMENT_SERVICE_URL}/payments",
            params={
                "amount": amount,
                "mode": mode,
                "delay_ms": delay_ms,
            },
            timeout=15.0,
        )

        payment_response.raise_for_status()
        payment_data = payment_response.json()

    except httpx.HTTPStatusError:
        logger.warning(
            "Payment Service returned HTTP %s for user_id=%s.",
            payment_response.status_code,
            user_id,
        )

        failure_message = "Payment Service returned an error"

        failed_order = save_order(
            db=db,
            user_id=user_id,
            amount=amount,
            order_status="FAILED",
            payment_status="FAILED",
            payment_message=failure_message,
        )

        return payment_failure_response(
            order=failed_order,
            message="Order could not be completed because payment failed",
            http_status=502,
        )

    except httpx.RequestError:
        logger.exception(
            "Payment Service request failed for user_id=%s.",
            user_id,
        )

        failure_message = (
            "Payment Service was unavailable; "
            "payment outcome is unknown"
        )

        unknown_order = save_order(
            db=db,
            user_id=user_id,
            amount=amount,
            order_status="FAILED",
            payment_status="UNKNOWN",
            payment_message=failure_message,
        )

        return payment_failure_response(
            order=unknown_order,
            message=(
                "Order could not be completed because "
                "payment status is unknown"
            ),
            http_status=503,
        )

    # STEP 3: SAVE SUCCESSFUL ORDER

    saved_order = save_order(
        db=db,
        user_id=user_id,
        amount=amount,
        order_status="SUCCESS",
        payment_status="SUCCESS",
        payment_message=payment_data.get(
            "message",
            "Payment processed successfully",
        ),
    )

    # STEP 4: RETURN SUCCESSFUL ORDER

    return jsonable_encoder({
        "message": "Order created successfully",
        "order_id": saved_order.id,
        "order": {
            "id": saved_order.id,
            "user_id": user_data["id"],
            "user_name": user_data["full_name"],
            "user_email": user_data["email"],
            "amount": saved_order.amount,
            "order_status": saved_order.order_status,
            "created_at": saved_order.created_at,
        },
        "payment": payment_data,
        "status": saved_order.order_status,
    })


# --------------------------------------------------
# GET ALL ORDERS
# --------------------------------------------------

@app.get("/orders")
def get_orders(
    user_id: int | None = Query(default=None, gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):

    query = db.query(Order)

    if user_id is not None:
        query = query.filter(Order.user_id == user_id)

    total_orders = query.count()

    orders = (
        query
        .order_by(Order.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total_orders": total_orders,
        "orders": [
            build_order_response(order)
            for order in orders
        ],
    }


# --------------------------------------------------
# GET ORDER BY ID
# --------------------------------------------------

@app.get("/orders/{order_id}")
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
):

    order = db.query(Order).filter(
        Order.id == order_id
    ).first()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    return build_order_response(order)
