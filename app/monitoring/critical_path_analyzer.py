
def analyze_critical_path(trace: dict) -> dict:
    """
    Build a span tree and estimate exclusive durations.

    Assumption: child spans are contained within their parent spans.
    Overlapping child intervals are merged to avoid double-counting.
    """

    spans = trace.get("spans", [])

    if not spans:
        return {
            "status": "NO_DATA",
            "critical_path": [],
            "message": "No spans available."
        }

    span_map = {}
    children = {}

    for span in spans:
        span_id = span["span_id"]
        span_map[span_id] = span
        children[span_id] = []

    for span in spans:
        parent_id = span.get("parent_span_id")

        if parent_id in span_map:
            children[parent_id].append(span["span_id"])

    def calculate_exclusive_duration(span_id):
        span = span_map[span_id]

        start = span["start_time_ns"]
        end = span["end_time_ns"]

        # Invalid or zero-duration intervals are treated as zero.
        if end <= start:
            return 0.0

        child_intervals = []

        for child_id in children[span_id]:
            child = span_map[child_id]

            child_start = max(start, child["start_time_ns"])
            child_end = min(end, child["end_time_ns"])

            if child_end > child_start:
                child_intervals.append((child_start, child_end))

        # Merge overlapping child intervals.
        child_intervals.sort()

        covered_ns = 0
        current_start = None
        current_end = None

        for interval_start, interval_end in child_intervals:
            if current_start is None:
                current_start = interval_start
                current_end = interval_end

            elif interval_start <= current_end:
                current_end = max(current_end, interval_end)

            else:
                covered_ns += current_end - current_start
                current_start = interval_start
                current_end = interval_end

        if current_start is not None:
            covered_ns += current_end - current_start

        total_ns = end - start
        exclusive_ns = max(0, total_ns - covered_ns)

        return exclusive_ns / 1_000_000

    root_ids = [
        span_id
        for span_id, span in span_map.items()
        if not span.get("parent_span_id")
    ]

    results = []

    def visit(span_id, depth=0):
        span = span_map[span_id]

        duration_ms = max(
            0,
            span["end_time_ns"] - span["start_time_ns"]
        ) / 1_000_000

        exclusive_ms = calculate_exclusive_duration(span_id)

        results.append({
            "service": span["service_name"],
            "operation": span["operation"],
            "span_id": span_id,
            "parent_span_id": span.get("parent_span_id"),
            "depth": depth,
            "duration_ms": round(duration_ms, 3),
            "exclusive_duration_ms": round(exclusive_ms, 3),
            "child_count": len(children[span_id]),
        })

        for child_id in children[span_id]:
            visit(child_id, depth + 1)

    for root_id in root_ids:
        visit(root_id)

    critical_path = sorted(
        results,
        key=lambda item: item["duration_ms"],
        reverse=True
    )

    return {
        "status": "ANALYZED",
        "total_spans": len(spans),
        "root_count": len(root_ids),
        "critical_path": critical_path,
    }
