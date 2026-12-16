
from app.monitoring.jaeger_client import get_normalized_trace
from app.monitoring.trace_analyzer import analyze_trace

TRACE_ID = "97c21d518a82ab018aee28ebe8fd9201"

# Retrieve actual trace data from Jaeger.
trace = get_normalized_trace(TRACE_ID)

# Analyze the trace.
result = analyze_trace(trace, slow_threshold_ms=500.0)

print("\n========== TRACE ANALYSIS ==========")
print("Status:", result["status"])
print("Services:", result["services"])
print("Total spans:", result["total_spans"])

print("\nRoot spans:")
for span in result["root_spans"]:
    print(span)

print("\nService dependencies:")
for dependency in result["dependencies"]:
    print(dependency)

print("\nEvidence:")
for item in result["evidence"]:
    print(item["type"])
    print(item["description"])
    print(item["details"])

print("\nError count:", result["error_count"])
print("Slow span count:", result["slow_span_count"])
