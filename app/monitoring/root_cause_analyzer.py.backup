
from datetime import timezone

from sqlalchemy.orm import Session

from app.models.service import Service
from app.models.incident import Incident
from app.models.dependency import ServiceDependency
from app.models.metric import ServiceMetric

from app.monitoring.anomaly_detector import detect_anomalies
from app.monitoring.jaeger_client import get_normalized_trace
from app.monitoring.trace_bottleneck_analyzer import (
    analyze_trace_bottlenecks,
)


def normalize_service_name(name: str) -> str:
    """Normalize service names for consistent comparison."""
    return "".join(
        character.lower()
        for character in name
        if character.isalnum()
    )


def analyze_root_cause(
    service_id: int,
    db: Session,
    trace_id: str | None = None,
):
    # Step 1: Find the service being investigated.
    service = db.get(Service, service_id)

    if service is None:
        return None

    # Step 2: Find the latest open incident for the target service.
    target_incident = (
        db.query(Incident)
        .filter(
            Incident.service_id == service_id,
            Incident.status == "OPEN",
        )
        .order_by(Incident.started_at.desc())
        .first()
    )

    # Step 3: Find the upstream dependencies.
    dependencies = (
        db.query(ServiceDependency)
        .filter(
            ServiceDependency.caller_service_id == service_id
        )
        .all()
    )

    # Step 4: Retrieve and analyze the requested trace, if supplied.
    trace_analysis = {
        "status": "NOT_REQUESTED",
        "trace_id": trace_id,
        "message": "No Trace ID was supplied.",
    }

    if trace_id:
        try:
            normalized_trace = get_normalized_trace(trace_id)

            trace_analysis = analyze_trace_bottlenecks(
                normalized_trace
            )

            trace_analysis["trace_id"] = trace_id

        except (ValueError, RuntimeError) as error:
            # Trace retrieval problems should not prevent
            # the existing health/incident RCA from running.
            trace_analysis = {
                "status": "UNAVAILABLE",
                "trace_id": trace_id,
                "message": str(error),
            }

    # Extract trace evidence only when analysis succeeded.
    trace_dependencies = (
        trace_analysis.get("dependencies", [])
        if trace_analysis.get("status") == "ANALYZED"
        else []
    )

    trace_errors = (
        trace_analysis.get("errors", [])
        if trace_analysis.get("status") == "ANALYZED"
        else []
    )

    trace_slow_spans = (
        trace_analysis.get("slow_spans", [])
        if trace_analysis.get("status") == "ANALYZED"
        else []
    )

    candidates = []

    # Step 5: Investigate each upstream dependency.
    for dependency in dependencies:

        upstream = db.get(
            Service,
            dependency.dependency_service_id,
        )

        if upstream is None:
            continue

        # Find the earliest open incident for this upstream service.
        incident = (
            db.query(Incident)
            .filter(
                Incident.service_id == upstream.id,
                Incident.status == "OPEN",
            )
            .order_by(Incident.started_at.asc())
            .first()
        )

        # Retrieve the latest 100 metrics in chronological order.
        metrics = (
            db.query(ServiceMetric)
            .filter(
                ServiceMetric.service_id == upstream.id
            )
            .order_by(ServiceMetric.checked_at.desc())
            .limit(100)
            .all()
        )

        metrics.reverse()

        response_times = [
            metric.response_time_ms
            for metric in metrics
        ]

        evidence = []
        score = 0

        # --------------------------------------------------
        # EXISTING EVIDENCE
        # --------------------------------------------------

        # Evidence 1: Upstream service has an open incident.
        if incident is not None:
            evidence.append("UPSTREAM_OPEN_INCIDENT")
            score += 40

        # Evidence 2: Latest upstream health status is DOWN.
        if metrics and metrics[-1].status == "DOWN":
            evidence.append("UPSTREAM_SERVICE_DOWN")
            score += 30

        # Evidence 3: Upstream response-time anomaly.
        if len(response_times) >= 20:
            try:
                anomalies = detect_anomalies(response_times)

                if any(anomalies[-5:]):
                    evidence.append(
                        "UPSTREAM_RESPONSE_TIME_ANOMALY"
                    )
                    score += 20

            except (ValueError, TypeError) as error:
                print(
                    f"Anomaly detection skipped for "
                    f"{upstream.name}: {error}"
                )

        # Evidence 4: Upstream incident started before target incident.
        if incident is not None and target_incident is not None:

            upstream_time = incident.started_at
            target_time = target_incident.started_at

            if upstream_time.tzinfo is None:
                upstream_time = upstream_time.replace(
                    tzinfo=timezone.utc
                )

            if target_time.tzinfo is None:
                target_time = target_time.replace(
                    tzinfo=timezone.utc
                )

            difference = (
                target_time - upstream_time
            ).total_seconds()

            if 0 <= difference <= 300:
                evidence.append("UPSTREAM_FAILED_FIRST")
                score += 10

        # --------------------------------------------------
        # TRACE-BASED EVIDENCE
        # --------------------------------------------------

        if trace_analysis.get("status") == "ANALYZED":

            # Confirm that the investigated service called
            # this upstream dependency in the trace.
            dependency_confirmed = any(
                normalize_service_name(
                    item.get("caller", "")
                ) == normalize_service_name(service.name)
                and normalize_service_name(
                    item.get("dependency", "")
                ) == normalize_service_name(upstream.name)
                for item in trace_dependencies
            )

            if dependency_confirmed:
                evidence.append(
                    "TRACE_DEPENDENCY_CONFIRMED"
                )

            # Find HTTP server errors belonging to the upstream.
            upstream_server_errors = [
                item
                for item in trace_errors
                if (
                    normalize_service_name(
                        item.get("service", "")
                    ) == normalize_service_name(upstream.name)
                    and item.get("span_kind") == "SERVER"
                )
            ]

            if dependency_confirmed and upstream_server_errors:
                evidence.append(
                    "TRACE_UPSTREAM_HTTP_ERROR"
                )
                score += 30

            # Find slow spans belonging to the upstream.
            upstream_slow_spans = [
                item
                for item in trace_slow_spans
                if (
                    normalize_service_name(
                        item.get("service", "")
                    ) == normalize_service_name(upstream.name)
                )
            ]

            if dependency_confirmed and upstream_slow_spans:
                evidence.append(
                    "TRACE_UPSTREAM_SLOW"
                )
                score += 10

        # Add the upstream service to suspected causes
        # only when evidence exists.
        if evidence:
            candidates.append({
                "service_id": upstream.id,
                "service_name": upstream.name,
                "incident_id": (
                    incident.id if incident else None
                ),
                "evidence": evidence,
                "confidence_score": min(score, 100),
            })

    # Step 6: Rank suspected causes by evidence score.
    candidates.sort(
        key=lambda item: item["confidence_score"],
        reverse=True,
    )

    # Step 7: Determine the overall diagnosis.
    if candidates:
        best_candidate = candidates[0]

        diagnosis = "POSSIBLE_UPSTREAM_ROOT_CAUSE"
        confidence = best_candidate["confidence_score"]

    else:
        diagnosis = "ROOT_CAUSE_NOT_IDENTIFIED"
        confidence = 0

    # Step 8: Return the investigation results.
    return {
        "investigated_service": {
            "id": service.id,
            "name": service.name,
        },
        "target_incident_id": (
            target_incident.id
            if target_incident
            else None
        ),
        "diagnosis": diagnosis,
        "confidence_score": confidence,
        "confidence_type": (
            "Heuristic evidence score, not probability"
        ),
        "suspected_causes": candidates,
        "trace_analysis": trace_analysis,
    }
