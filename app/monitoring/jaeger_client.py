
import httpx

JAEGER_BASE_URL = "http://localhost:16686"


def fetch_trace(trace_id: str) -> dict:
    """
    Retrieve a distributed trace from Jaeger v2.
    """
    if not trace_id or len(trace_id) != 32:
        raise ValueError("A valid 32-character Trace ID is required")

    url = f"{JAEGER_BASE_URL}/api/v3/traces/{trace_id}"

    try:
        response = httpx.get(url, timeout=10.0)
        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Jaeger returned HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Could not connect to Jaeger. Check whether it is running."
        ) from exc


def get_attribute_value(attributes: list, key: str):
    """Extract an attribute value from an OTLP attribute list."""
    for attribute in attributes or []:
        if attribute.get("key") == key:
            value = attribute.get("value", {})

            for value_type in (
                "stringValue",
                "intValue",
                "doubleValue",
                "boolValue",
            ):
                if value_type in value:
                    return value[value_type]

    return None


def normalize_trace(trace_data: dict) -> dict:
    """
    Convert Jaeger's OTLP trace response into a simpler structure.
    Supports both HTTP status-code attribute conventions.
    """

    resource_spans = (
        trace_data.get("result", {}).get("resourceSpans", [])
    )

    normalized_spans = []
    services = set()

    for resource_span in resource_spans:
        resource_attributes = resource_span.get(
            "resource", {}
        ).get("attributes", [])

        service_name = get_attribute_value(
            resource_attributes, "service.name"
        ) or "unknown"

        services.add(service_name)

        for scope_span in resource_span.get("scopeSpans", []):
            for span in scope_span.get("spans", []):

                start_ns = int(span["startTimeUnixNano"])
                end_ns = int(span["endTimeUnixNano"])

                attributes = span.get("attributes", [])

                status_code = get_attribute_value(
                    attributes, "http.response.status_code"
                )

                if status_code is None:
                    status_code = get_attribute_value(
                        attributes, "http.status_code"
                    )

                normalized_spans.append({
                    "trace_id": span.get("traceId"),
                    "span_id": span.get("spanId"),
                    "parent_span_id": span.get("parentSpanId") or None,
                    "service_name": service_name,
                    "operation": span.get("name"),
                    "kind": span.get("kind"),
                    "start_time_ns": start_ns,
                    "end_time_ns": end_ns,
                    "duration_ms": max(
                        0, end_ns - start_ns
                    ) / 1_000_000,
                    "http_method": get_attribute_value(
                        attributes, "http.method"
                    ),
                    "http_status_code": status_code,
                    "http_url": get_attribute_value(
                        attributes, "http.url"
                    ),
                })

    return {
        "services": sorted(services),
        "total_spans": len(normalized_spans),
        "spans": normalized_spans,
    }


def get_normalized_trace(trace_id: str) -> dict:
    """Fetch and normalize a trace in one call."""
    raw_trace = fetch_trace(trace_id)
    return normalize_trace(raw_trace)
