
def normalize_span_kind(kind):
    """
    Convert OpenTelemetry span kind into a readable string.

    OTLP SpanKind values:
    0 = UNSPECIFIED
    1 = INTERNAL
    2 = SERVER
    3 = CLIENT
    4 = PRODUCER
    5 = CONSUMER
    """

    numeric_kinds = {
        0: "UNSPECIFIED",
        1: "INTERNAL",
        2: "SERVER",
        3: "CLIENT",
        4: "PRODUCER",
        5: "CONSUMER",
    }

    if isinstance(kind, int):
        return numeric_kinds.get(kind, "UNKNOWN")

    if isinstance(kind, str):
        normalized = kind.upper()

        if normalized.startswith("SPAN_KIND_"):
            normalized = normalized.replace("SPAN_KIND_", "")

        if normalized.isdigit():
            return numeric_kinds.get(int(normalized), "UNKNOWN")

        return normalized

    return "UNKNOWN"


def analyze_trace_bottlenecks(
    trace: dict,
    slow_threshold_ms: float = 500.0,
    clock_tolerance_ms: float = 10.0,
) -> dict:
    """
    Analyze a distributed trace.

    Features:
    - Service-level span summaries
    - Slow span detection
    - Server-side HTTP error detection
    - Client-side HTTP error detection
    - Cross-service dependency detection
    - Cross-service timing inconsistency detection

    Server and client errors are counted separately.
    Internal spans are not counted as independent HTTP failures.

    Span durations are not added together because nested spans
    can overlap and represent the same elapsed time.
    """

    spans = trace.get("spans", [])

    if not spans:
        return {
            "status": "NO_DATA",
            "message": "No spans found in the trace.",
            "total_spans": 0,
            "service_count": 0,
            "services": [],
            "slow_spans": [],
            "errors": [],
            "client_errors": [],
            "dependencies": [],
            "timing_warnings": [],
            "thresholds": {
                "slow_threshold_ms": slow_threshold_ms,
                "clock_tolerance_ms": clock_tolerance_ms,
            },
        }

    # Create a span lookup for parent-child relationships.
    span_by_id = {
        span["span_id"]: span
        for span in spans
        if span.get("span_id")
    }

    service_data = {}
    slow_spans = []
    errors = []
    client_errors = []
    dependencies = []
    timing_warnings = []

    for span in spans:

        service = span.get("service_name", "unknown")
        operation = span.get("operation")
        span_id = span.get("span_id")

        duration = max(
            0.0,
            float(span.get("duration_ms", 0.0))
        )

        status_code = span.get("http_status_code")
        kind = normalize_span_kind(span.get("kind"))

        # --------------------------------------------------
        # 1. SERVICE SUMMARY
        # --------------------------------------------------

        if service not in service_data:
            service_data[service] = {
                "service": service,
                "span_count": 0,
                "server_span_count": 0,
                "client_span_count": 0,
                "internal_span_count": 0,
                "other_span_count": 0,
                "slow_span_count": 0,
                "error_count": 0,
                "client_error_count": 0,
                "max_duration_ms": 0.0,
                "slowest_operation": None,
            }

        summary = service_data[service]
        summary["span_count"] += 1

        # Classify span kind.
        if kind == "SERVER":
            summary["server_span_count"] += 1

        elif kind == "CLIENT":
            summary["client_span_count"] += 1

        elif kind == "INTERNAL":
            summary["internal_span_count"] += 1

        else:
            summary["other_span_count"] += 1

        # Track maximum duration.
        if duration > summary["max_duration_ms"]:
            summary["max_duration_ms"] = duration
            summary["slowest_operation"] = operation

        # --------------------------------------------------
        # 2. SLOW SPAN DETECTION
        # --------------------------------------------------

        if duration > 0 and duration >= slow_threshold_ms:

            summary["slow_span_count"] += 1

            slow_spans.append({
                "service": service,
                "operation": operation,
                "span_kind": kind,
                "duration_ms": round(duration, 3),
                "span_id": span_id,
            })

        # --------------------------------------------------
        # 3. HTTP ERROR DETECTION
        # --------------------------------------------------

        is_http_error = False

        if status_code is not None:
            try:
                is_http_error = int(status_code) >= 400
            except (ValueError, TypeError):
                is_http_error = False

        if is_http_error:

            error = {
                "service": service,
                "operation": operation,
                "span_kind": kind,
                "status_code": status_code,
                "span_id": span_id,
            }

            if kind == "SERVER":

                # Failed incoming request handled by this service.
                summary["error_count"] += 1
                errors.append(error)

            elif kind == "CLIENT":

                # Failed outgoing request to another service.
                summary["client_error_count"] += 1
                client_errors.append(error)

            # INTERNAL spans are not counted as independent
            # HTTP request failures.

        # --------------------------------------------------
        # 4. SERVICE DEPENDENCY DETECTION
        # --------------------------------------------------

        parent_id = span.get("parent_span_id")
        parent = span_by_id.get(parent_id)

        if parent is None:
            continue

        parent_service = parent.get(
            "service_name",
            "unknown"
        )

        if parent_service != service:

            dependency = {
                "caller": parent_service,
                "dependency": service,
                "operation": operation,
                "span_id": span_id,
            }

            if dependency not in dependencies:
                dependencies.append(dependency)

            # --------------------------------------------------
            # 5. CROSS-SERVICE TIMING CHECK
            # --------------------------------------------------

            parent_start = parent.get("start_time_ns")
            parent_end = parent.get("end_time_ns")

            child_start = span.get("start_time_ns")
            child_end = span.get("end_time_ns")

            if None not in (
                parent_start,
                parent_end,
                child_start,
                child_end,
            ):

                outside_ns = max(
                    0,
                    parent_start - child_start,
                    child_end - parent_end,
                )

                outside_ms = outside_ns / 1_000_000

                if outside_ms > clock_tolerance_ms:

                    timing_warnings.append({
                        "parent_service": parent_service,
                        "child_service": service,
                        "parent_operation": parent.get(
                            "operation"
                        ),
                        "child_operation": operation,
                        "outside_parent_interval_ms": round(
                            outside_ms, 3
                        ),
                        "message": (
                            "Child span extends outside its parent "
                            "interval. Possible clock skew or "
                            "instrumentation timing inconsistency."
                        ),
                    })

    # --------------------------------------------------
    # 6. SORT SLOW SPANS
    # --------------------------------------------------

    slow_spans.sort(
        key=lambda item: item["duration_ms"],
        reverse=True,
    )

    # --------------------------------------------------
    # 7. PREPARE SERVICE SUMMARIES
    # --------------------------------------------------

    services = list(service_data.values())

    for item in services:
        item["max_duration_ms"] = round(
            item["max_duration_ms"],
            3
        )

    services.sort(
        key=lambda item: item["max_duration_ms"],
        reverse=True,
    )

    # --------------------------------------------------
    # 8. RETURN ANALYSIS
    # --------------------------------------------------

    return {
        "status": "ANALYZED",
        "total_spans": len(spans),
        "service_count": len(services),
        "services": services,
        "slow_spans": slow_spans,
        "errors": errors,
        "client_errors": client_errors,
        "dependencies": dependencies,
        "timing_warnings": timing_warnings,
        "thresholds": {
            "slow_threshold_ms": slow_threshold_ms,
            "clock_tolerance_ms": clock_tolerance_ms,
        },
    }

