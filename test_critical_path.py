
from app.monitoring.jaeger_client import get_normalized_trace
from app.monitoring.critical_path_analyzer import analyze_critical_path

TRACE_ID = "97c21d518a82ab018aee28ebe8fd9201"

trace = get_normalized_trace(TRACE_ID)

result = analyze_critical_path(trace)

print("\n========== CRITICAL PATH ANALYSIS ==========")
print("Status:", result["status"])
print("Total spans:", result["total_spans"])

for span in result["critical_path"]:
    indentation = "  " * span["depth"]

    print(
        f"{indentation}{span['service']} | "
        f"{span['operation']}"
    )

    print(
        f"{indentation}Total: {span['duration_ms']} ms | "
        f"Exclusive: {span['exclusive_duration_ms']} ms | "
        f"Children: {span['child_count']}"
    )
