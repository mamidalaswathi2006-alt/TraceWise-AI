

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
    service = db.get(Service, service_id)

    if service is None:
        return None

    target_incident = (
        db.query(Incident)
        .filter(
            Incident.service_id == service_id,
            Incident.status == "OPEN",
        )
        .order_by(Incident.started_at.desc())
        .first()
    )

    dependencies = (
        db.query(ServiceDependency)
        .filter(
            ServiceDependency.caller_service_id == service_id
        )
        .all()
    )

    # Analyze the supplied distributed trace.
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
            trace_analysis = {
                "status": "UNAVAILABLE",
                "trace_id": trace_id,
                "message": str(error),
            }

    trace_available = (
        trace_analysis.get("status") == "ANALYZED"
    )

    trace_dependencies = (
        trace_analysis.get("dependencies", [])
        if trace_available else []
    )

    trace_errors = (
        trace_analysis.get("errors", [])
        if trace_available else []
    )

    trace_slow_spans = (
        trace_analysis.get("slow_spans", [])
        if trace_available else []
    )

    candidates = []

    for dependency in dependencies:

        upstream = db.get(
            Service,
            dependency.dependency_service_id,
        )

        if upstream is None:
            continue

        incident = (
            db.query(Incident)
            .filter(
                Incident.service_id == upstream.id,
                Incident.status == "OPEN",
            )
            .order_by(Incident.started_at.asc())
            .first()
        )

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
            if metric.response_time_ms is not None
        ]

        evidence = []
        score = 0

        # Primary evidence determines whether a service
        # can become a suspected root cause.
        primary_failure_evidence = False

        # 1. An open upstream incident.
        if incident is not None:
            evidence.append("UPSTREAM_OPEN_INCIDENT")
            score += 40
            primary_failure_evidence = True

        # 2. Latest health metric reports DOWN.
        if metrics and metrics[-1].status == "DOWN":
            evidence.append("UPSTREAM_SERVICE_DOWN")
            score += 30
            primary_failure_evidence = True

        # 3. Response-time anomaly.
        # This is supporting evidence, not proof of failure.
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

        # 4. Upstream incident occurred before target incident.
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

        # 5. Trace-based dependency and failure evidence.
        if trace_available:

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

            # Only upstream SERVER errors count as
            # direct evidence of an upstream HTTP failure.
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
                primary_failure_evidence = True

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
                primary_failure_evidence = True

        # Do not classify a dependency as a suspected cause
        # merely because it participated in the transaction
        # or exhibited an isolated statistical anomaly.
        if primary_failure_evidence:
            candidates.append({
                "service_id": upstream.id,
                "service_name": upstream.name,
                "incident_id": (
                    incident.id if incident else None
                ),
                "evidence": evidence,
                "confidence_score": min(score, 100),
            })

    # Rank by heuristic evidence score.
    candidates.sort(
        key=lambda item: item["confidence_score"],
        reverse=True,
    )

    if candidates:
        best_candidate = candidates[0]
        diagnosis = "POSSIBLE_UPSTREAM_ROOT_CAUSE"
        confidence = best_candidate["confidence_score"]
    else:
        diagnosis = "ROOT_CAUSE_NOT_IDENTIFIED"
        confidence = 0

    return {
        "investigated_service": {
            "id": service.id,
            "name": service.name,
        },
        "target_incident_id": (
            target_incident.id
            if target_incident else None
        ),
        "diagnosis": diagnosis,
        "confidence_score": confidence,
        "confidence_type": (
            "Heuristic evidence score, not probability"
        ),
        "suspected_causes": candidates,
        "trace_analysis": trace_analysis,
    }
