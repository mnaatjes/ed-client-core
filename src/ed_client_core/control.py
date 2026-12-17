"""Typed control-plane DTOs for non-game ed-telemetry SSE emissions (ADR-0005, ADR-0006)."""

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


@dataclass(frozen=True)
class GameProcessEvent:
    """Host OS game process lifecycle event or snapshot from ed-telemetry (ADR-0006)."""

    state: str
    is_running: bool
    pid: int | None = None
    process_name: str | None = None
    started_at_utc: str | None = None
    last_telemetry_at_utc: str | None = None
    exit_reason: str | None = None
    previous_state: str | None = None
    timestamp: str = ""


type ControlFrame = StreamConnectedEvent | FileDeltaEvent | TelemetryAuditEvent | GameProcessEvent


def hydrate_game_process_payload(
    inner: Mapping[str, Any],
    *,
    fallback_timestamp: str = "",
) -> GameProcessEvent | None:
    """Hydrate a decoded game-process JSON mapping (from SSE or REST) into GameProcessEvent."""
    state = inner.get("state")
    is_running = inner.get("is_running")
    if not isinstance(state, str) or not isinstance(is_running, bool):
        return None

    raw_pid = inner.get("pid")
    pid = raw_pid if isinstance(raw_pid, int) and not isinstance(raw_pid, bool) else None

    def _opt_str(key: str) -> str | None:
        val = inner.get(key)
        return val if isinstance(val, str) else None

    ts = _opt_str("timestamp") or fallback_timestamp
    return GameProcessEvent(
        state=state,
        is_running=is_running,
        pid=pid,
        process_name=_opt_str("process_name"),
        started_at_utc=_opt_str("started_at_utc"),
        last_telemetry_at_utc=_opt_str("last_telemetry_at_utc"),
        exit_reason=_opt_str("exit_reason"),
        previous_state=_opt_str("previous_state"),
        timestamp=ts,
    )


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

    if topic == "telemetry.lifecycle":
        lifecycle_inner = unwrap_envelope(raw)
        if lifecycle_inner is None:
            return None
        outer_ts = raw.get("timestamp")
        return hydrate_game_process_payload(
            lifecycle_inner,
            fallback_timestamp=outer_ts if isinstance(outer_ts, str) else "",
        )

    if raw.get("event") == "connected" and not topic:
        ts = raw.get("timestamp")
        return StreamConnectedEvent(timestamp=ts if isinstance(ts, str) else "")

    return None
