"""CMMS Preventive Work Order Formatter (IBM Maximo / SIGMA MANSIS).

Translates PdM anomaly detections on critical power and cooling assets into
standardized preventive maintenance work order payloads containing priority
classification and recommended Method of Procedure (MOP) identifiers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, TypedDict
import uuid

CMMSPriority = Literal["P1-CRITICAL", "P2-HIGH", "P3-MEDIUM", "P4-LOW"]
SubsystemType = Literal["epms", "bms", "cooling"]

# Standard Operating / Method of Procedure (MOP) lookup by degraded subsystem
DEFAULT_MOP_REGISTRY: dict[SubsystemType, str] = {
    "bms": "MOP-UPS-500KVA-IGBT-THERMAL-01",
    "epms": "MOP-UPS-500KVA-CAP-HARMONICS-02",
    "cooling": "MOP-COOL-LOOP-PUMP-CAVITATION-03",
}


class CMMSWorkOrderPayload(TypedDict):
    """Preventive Maintenance Work Order payload compatible with Maximo / MANSIS."""

    work_order_ref: str
    created_at_utc: str
    work_type: Literal["PM-PREDICTIVE"]
    status: Literal["WAPPR"]
    site_id: str
    asset_id: str
    subsystem: SubsystemType
    priority: CMMSPriority
    recommended_mop_id: str
    health_score: float
    anomaly_summary: str


def _resolve_priority(health_score: float) -> CMMSPriority:
    """Map a [0.0, 100.0] asset health score to a CMMS priority tier."""
    if health_score < 30.0:
        return "P1-CRITICAL"
    if health_score < 55.0:
        return "P2-HIGH"
    if health_score < 75.0:
        return "P3-MEDIUM"
    return "P4-LOW"


def build_preventive_work_order(
    asset_id: str,
    site_id: str,
    subsystem: SubsystemType,
    health_score: float,
    anomaly_summary: str,
    recommended_mop_id: str | None = None,
) -> CMMSWorkOrderPayload:
    """Format a CMMS-ready preventive maintenance work order payload.

    Compatible with enterprise REST/webhook ingestion schemas used by
    IBM Maximo (`MXWO` / OSLC JSON) and SIGMA MANSIS (`OT Preventiva`).

    Args:
        asset_id: Target critical infrastructure asset tag (e.g., `"ups-500kva-01"`).
        site_id: Data center facility identifier (e.g., `"dc-site-01"`).
        subsystem: Dominant degraded subsystem (`"epms"`, `"bms"`, or `"cooling"`).
        health_score: Normalized asset health score in range `[0.0, 100.0]`.
        anomaly_summary: Concise engineering summary of the detected anomaly.
        recommended_mop_id: Optional explicit MOP document ID override.

    Returns:
        Structured `CMMSWorkOrderPayload` dictionary ready for serialization.

    Raises:
        ValueError: If `health_score` is outside `[0.0, 100.0]`.
    """
    if not 0.0 <= health_score <= 100.0:
        raise ValueError("`health_score` must be between 0.0 and 100.0 inclusive.")

    mop_id = recommended_mop_id or DEFAULT_MOP_REGISTRY[subsystem]
    priority = _resolve_priority(health_score)

    # TODO(Milestone 6 - Enterprise CMMS Integration):
    # Add deduplication window checks (suppress duplicate open `WAPPR` work orders
    # for the same `asset_id` + `subsystem`) and an optional authenticated REST
    # client adapter loaded from `.env` (`CMMS_API_BASE_URL`, `CMMS_API_TOKEN`).
    return CMMSWorkOrderPayload(
        work_order_ref=f"PDM-{uuid.uuid4().hex[:8].upper()}",
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        work_type="PM-PREDICTIVE",
        status="WAPPR",
        site_id=site_id,
        asset_id=asset_id,
        subsystem=subsystem,
        priority=priority,
        recommended_mop_id=mop_id,
        health_score=round(health_score, 2),
        anomaly_summary=anomaly_summary,
    )
