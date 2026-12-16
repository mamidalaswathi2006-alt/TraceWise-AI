
from app.monitoring.jaeger_client import get_normalized_trace
from app.monitoring.trace_bottleneck_analyzer import (
    analyze_trace_bottlenecks,
)

TRACE_ID = "96857df7794a06af3a64d9ab6ea6039a"

trace = get_normalized_trace(TRACE_ID)

result = analyze_trace_bottlenecks(
    trace,
    slow_threshold_ms=500.0,
    clock_tolerance_ms=10.0,
)

print("\n========== TRACE BOTTLENECK ANALYSIS ==========")
print("Status:", result["status"])
print("Total spans:", result["total_spans"])

print("\n--- SERVICE SUMMARY ---")
for service in result["services"]:
    print(service)

print("\n--- SLOW SPANS ---")
for span in result["slow_spans"]:
    print(span)

print("\n--- HTTP ERRORS ---")
for error in result["errors"]:
    print(error)

print("\n--- SERVICE DEPENDENCIES ---")
for dependency in result["dependencies"]:
    print(dependency)

print("\n--- TIMING WARNINGS ---")
for warning in result["timing_warnings"]:
    print(warning)
