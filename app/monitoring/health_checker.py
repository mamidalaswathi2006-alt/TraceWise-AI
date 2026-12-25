import time
import httpx


def check_service_health(base_url: str):
    normalized_url = base_url.rstrip("/")
    health_url = f"{normalized_url}/health"

    start_time = time.perf_counter()

    try:
        response = httpx.get(
            health_url,
            timeout=5.0
        )

        # Fall back to the root endpoint when /health is unavailable.
        if response.status_code in (404, 405):
            response = httpx.get(
                normalized_url,
                timeout=5.0
            )

        response_time = (
            time.perf_counter() - start_time
        ) * 1000

        return {
            "status": "UP" if response.is_success else "DOWN",
            "status_code": response.status_code,
            "response_time_ms": round(response_time, 2)
        }

    except httpx.RequestError:
        response_time = (
            time.perf_counter() - start_time
        ) * 1000

        return {
            "status": "DOWN",
            "status_code": None,
            "response_time_ms": round(response_time, 2)
        }
