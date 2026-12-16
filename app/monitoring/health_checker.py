
import time
import httpx


def check_service_health(base_url: str):
    health_url = f"{base_url.rstrip('/')}/health"
    start_time = time.perf_counter()

    try:
        response = httpx.get(
            health_url,
            timeout=5.0
        )

        response_time = (time.perf_counter() - start_time) * 1000

        return {
            "status": "UP" if response.is_success else "DOWN",
            "status_code": response.status_code,
            "response_time_ms": round(response_time, 2)
        }

    except httpx.RequestError:
        response_time = (time.perf_counter() - start_time) * 1000

        return {
            "status": "DOWN",
            "status_code": None,
            "response_time_ms": round(response_time, 2)
        }
