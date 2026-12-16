
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "application": "TraceWise AI",
        "status": "Healthy"
    }
