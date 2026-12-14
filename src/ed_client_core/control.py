"""Typed control-plane DTOs for non-game ed-telemetry SSE emissions (ADR-0005)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ed_client_core.envelope import unwrap_envelope


@dataclass(frozen=True)
class StreamConnectedEvent:
    """Transport control signal emitted once when an SSE stream opens."""

    timestamp: str = ""


@dataclass(frozen=True)
class FileDeltaEvent:
    """Claim-check notification emitted when a companion or journal file changes."""

    target: str
    action: str
    raw_hash: str = ""
    timestamp: str = ""


@dataclass(frozen=True)
class TelemetryAuditEvent:
    """Daemon control-plane audit event emitted on watcher lifecycle transitions or hiccups."""

    timestamp: str
    action: str
    target_path: str
    detail: str = ""


type ControlFrame = StreamConnectedEvent | FileDeltaEvent | TelemetryAuditEvent


def hydrate_control_frame(raw: Mapping[str, Any]) -> ControlFrame | None:
    """Hydrate a non-game ed-telemetry control frame, or return None for game-data frames."""
    topic = raw.get("topic")

    if topic == "telemetry.file_delta":
        inner = unwrap_envelope(raw) or dict(raw)
        target = inner.get("target")
        action = inner.get("action")
        if isinstance(target, str) and isinstance(action, str):
            return FileDeltaEvent(
                target=target,
                action=action,
                raw_hash=str(inner.get("raw_hash", "")),
                timestamp=str(inner.get("timestamp", raw.get("timestamp", ""))),
            )
        return None

    if topic == "telemetry.audit":
        audit_inner = unwrap_envelope(raw)
        if audit_inner is None:
            return None
        action = audit_inner.get("action")
        target_path = audit_inner.get("target_path")
        if isinstance(action, str) and isinstance(target_path, str):
            return TelemetryAuditEvent(
                timestamp=str(audit_inner.get("timestamp", raw.get("timestamp", ""))),
                action=action,
                target_path=target_path,
                detail=str(audit_inner.get("detail", "")),
            )
        return None

    if raw.get("event") == "connected" and not topic:
        ts = raw.get("timestamp")
        return StreamConnectedEvent(timestamp=ts if isinstance(ts, str) else "")

    return None
