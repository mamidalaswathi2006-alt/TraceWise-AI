
from app.monitoring.jaeger_client import normalize_trace

sample_trace = {
    "result": {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {
                            "key": "service.name",
                            "value": {"stringValue": "payment-service"}
                        }
                    ]
                },
                "scopeSpans": [
                    {
                        "spans": [
                            {
                                "traceId": "a" * 32,
                                "spanId": "b" * 16,
                                "name": "POST /payments",
                                "kind": 2,
                                "startTimeUnixNano": "1000000",
                                "endTimeUnixNano": "3500000",
                                "attributes": [
                                    {
                                        "key": "http.status_code",
                                        "value": {"intValue": "500"}
                                    }
                                ]
                            },
                            {
                                "traceId": "a" * 32,
                                "spanId": "c" * 16,
                                "name": "POST /payments",
                                "kind": 2,
                                "startTimeUnixNano": "1000000",
                                "endTimeUnixNano": "3500000",
                                "attributes": [
                                    {
                                        "key": "http.response.status_code",
                                        "value": {"intValue": "502"}
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        ]
    }
}

result = normalize_trace(sample_trace)

for span in result["spans"]:
    print(
        span["operation"],
        "HTTP status:",
        span["http_status_code"]
    )

assert result["spans"][0]["http_status_code"] == "500"
assert result["spans"][1]["http_status_code"] == "502"

print("\nBoth HTTP status-code conventions passed!")
