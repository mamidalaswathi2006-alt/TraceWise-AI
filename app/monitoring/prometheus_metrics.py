
from prometheus_client import Counter, Gauge, Histogram, CollectorRegistry

# Dedicated registry avoids conflicts with the default Prometheus registry.
REGISTRY = CollectorRegistry()

HTTP_REQUESTS = Counter(
    "tracewise_http_requests_total",
    "Total HTTP requests handled by TraceWise AI",
    ["method", "endpoint", "status_code"],
    registry=REGISTRY,
)

HTTP_REQUEST_DURATION = Histogram(
    "tracewise_http_request_duration_seconds",
    "HTTP request processing duration in seconds",
    ["method", "endpoint"],
    registry=REGISTRY,
)

ACTIVE_REQUESTS = Gauge(
    "tracewise_active_requests",
    "Number of HTTP requests currently being processed",
    registry=REGISTRY,
)
