
def analyze_trace(trace: dict, slow_threshold_ms: float = 500.0) -> dict:
    """
    Analyze a normalized Jaeger trace for errors, slow spans,
    and service dependencies.
    """

    spans = trace.get("spans", [])

    if not spans:
        return {
            "status": "NO_DATA",
            "message": "No spans found in the trace.",
            "evidence": [],
            "dependencies": [],
        }

    span_by_id = {
        span["span_id"]: span
        for span in spans
    }

    root_spans = [
        span for span in spans
        if not span.get("parent_span_id")
    ]

    errors = []
    slow_spans = []
    dependencies = []

    for span in spans:
        status_code = span.get("http_status_code")
        duration = span.get("duration_ms", 0)

        # Detect HTTP failures.
        if status_code is not None and int(status_code) >= 400:
            errors.append({
                "service": span["service_name"],
                "operation": span["operation"],
                "status_code": status_code,
                "span_id": span["span_id"],
            })

        # Ignore zero-duration spans when evaluating latency.
        if duration > 0 and duration >= slow_threshold_ms:
            slow_spans.append({
                "service": span["service_name"],
                "operation": span["operation"],
                "duration_ms": duration,
                "span_id": span["span_id"],
            })

        # Build parent-child service relationships.
        parent_id = span.get("parent_span_id")
        parent = span_by_id.get(parent_id)

        if parent and parent["service_name"] != span["service_name"]:
            dependencies.append({
                "caller": parent["service_name"],
                "dependency": span["service_name"],
                "operation": span["operation"],
                "span_id": span["span_id"],
            })

    evidence = []

    if errors:
        evidence.append({
            "type": "HTTP_ERROR",
            "description": "One or more spans returned HTTP errors.",
            "details": errors,
        })

    if slow_spans:
        evidence.append({
            "type": "SLOW_SPAN",
            "description": "One or more spans exceeded the latency threshold.",
            "details": slow_spans,
        })

    if not errors and not slow_spans:
        evidence.append({
            "type": "NO_THRESHOLD_VIOLATION",
            "description": (
                "No HTTP errors or spans exceeding the configured "
                "latency threshold were found."
            ),
            "details": [],
        })

    root_details = [
        {
            "service": span["service_name"],
            "operation": span["operation"],
            "duration_ms": span["duration_ms"],
            "span_id": span["span_id"],
        }
        for span in root_spans
    ]

    return {
        "status": "ANALYZED",
        "services": trace.get("services", []),
        "total_spans": len(spans),
        "root_spans": root_details,
        "error_count": len(errors),
        "slow_span_count": len(slow_spans),
        "dependencies": dependencies,
        "evidence": evidence,
    }
