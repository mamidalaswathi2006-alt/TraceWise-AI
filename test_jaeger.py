
from app.monitoring.jaeger_client import get_normalized_trace

TRACE_ID = "97c21d518a82ab018aee28ebe8fd9201"

trace = get_normalized_trace(TRACE_ID)

print("\n--- TRACE SUMMARY ---")
print("Services:", trace["services"])
print("Total spans:", trace["total_spans"])

print("\n--- SPAN DETAILS ---")

for span in trace["spans"]:
    print(
        f"Service: {span['service_name']} | "
        f"Operation: {span['operation']} | "
        f"Duration: {span['duration_ms']:.3f} ms | "
        f"Status: {span['http_status_code']} | "
        f"Span ID: {span['span_id']} | "
        f"Parent ID: {span['parent_span_id']}"
    )
