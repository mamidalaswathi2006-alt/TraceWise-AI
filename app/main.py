
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from app.api.routes import (
    health,
    services,
    monitoring,
    incidents,
    metrics,
    anomalies,
    dependencies,
    root_cause,
    correlation,
    ai_history,
)

from app.monitoring.scheduler import scheduler
from app.database.init_db import init_db

from app.monitoring.prometheus_metrics import (
    REGISTRY,
    HTTP_REQUESTS,
    HTTP_REQUEST_DURATION,
    ACTIVE_REQUESTS,
)


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create missing database tables before monitoring starts.
    init_db()
    print("TraceWise database initialized successfully!")

    scheduler.start()
    print("TraceWise automatic monitoring started!")

    yield

    scheduler.shutdown(wait=False)
    print("TraceWise monitoring stopped!")


# FastAPI application
app = FastAPI(
    title="TraceWise AI",
    description=(
        "Intelligent Application Monitoring, "
        "Anomaly Detection and Root Cause Analysis"
    ),
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://tracewise-ai-frontend.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Prometheus monitoring middleware
@app.middleware("http")
async def prometheus_monitoring(request: Request, call_next):
    # Do not count Prometheus scraping requests.
    if request.url.path == "/metrics":
        return await call_next(request)

    ACTIVE_REQUESTS.inc()

    method = request.method
    status_code = "500"
    endpoint = request.url.path
    start_time = None

    import time
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
        status_code = str(response.status_code)

        # Use the route template to avoid high-cardinality URL labels.
        route = request.scope.get("route")
        if route and getattr(route, "path", None):
            endpoint = route.path

        return response

    finally:
        duration = time.perf_counter() - start_time

        HTTP_REQUESTS.labels(
            method=method,
            endpoint=endpoint,
            status_code=status_code,
        ).inc()

        HTTP_REQUEST_DURATION.labels(
            method=method,
            endpoint=endpoint,
        ).observe(duration)

        ACTIVE_REQUESTS.dec()


# Prometheus metrics endpoint
@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return Response(
        content=generate_latest(REGISTRY),
        media_type=CONTENT_TYPE_LATEST,
    )


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to TraceWise AI",
        "project": "TraceWise AI",
        "status": "Running",
    }


# Health API
app.include_router(health.router)


# Service management API
app.include_router(
    services.router,
    prefix="/services",
    tags=["Services"],
)


# Monitoring API
app.include_router(
    monitoring.router,
    prefix="/monitoring",
    tags=["Monitoring"],
)


# Incident management API
app.include_router(
    incidents.router,
    prefix="/incidents",
    tags=["Incidents"],
)


# Historical metrics API
app.include_router(
    metrics.router,
    prefix="/metrics",
    tags=["Metrics"],
)


# Anomaly detection API
app.include_router(
    anomalies.router,
    prefix="/anomalies",
    tags=["Anomaly Detection"],
)


# Service dependency API
app.include_router(
    dependencies.router,
    prefix="/dependencies",
    tags=["Service Dependencies"],
)


# Root cause analysis API
app.include_router(
    root_cause.router,
    prefix="/root-cause",
    tags=["Root Cause Analysis"],
)


# Failure correlation API
app.include_router(
    correlation.router,
    prefix="/correlation",
    tags=["Failure Correlation"],
)


# AI investigation history API
app.include_router(
    ai_history.router,
    prefix="/ai-history",
    tags=["AI Investigation History"],
)
