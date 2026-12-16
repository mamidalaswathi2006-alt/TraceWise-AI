
import asyncio
from typing import Literal

from fastapi import FastAPI, HTTPException, Query

from app.monitoring.tracing import configure_tracing


app = FastAPI(
    title="TraceWise Payment Service",
    description="Sample Payment Microservice",
    version="1.0.0"
)

configure_tracing(app, "payment-service")


@app.get("/")
def home():
    return {
        "service": "Payment Service",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {
        "service": "Payment Service",
        "status": "Healthy"
    }


@app.post("/payments")
async def process_payment(
    amount: float,
    mode: Literal["normal", "slow", "error"] = "normal",
    delay_ms: int = Query(default=2000, ge=100, le=10000)
):
    # Simulate a slow payment operation.
    if mode == "slow":
        await asyncio.sleep(delay_ms / 1000)

    # Simulate a payment processing failure.
    if mode == "error":
        raise HTTPException(
            status_code=500,
            detail="Simulated Payment Service failure"
        )

    return {
        "message": "Payment processed successfully",
        "amount": amount,
        "status": "SUCCESS",
        "simulation_mode": mode
    }
