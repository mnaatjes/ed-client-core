---
title: "ADR 0006: `GameProcessEvent` Control-Plane DTO and Lifecycle Hydration"
status: "Accepted"
tags: ["adr", "architecture", "ed-client-core", "control-plane", "game-process"]
created_at: "2026-12-17"
last_updated_at: "2026-12-17"
traceability:
  rfcs:
    - "https://github.com/mnaatjes/ed-telemetry/blob/main/architecture/rfcs/0001_game_process_monitor_and_cross_fleet_lifecycle_contract.md"
  designs:
    - "../designs/0001_game_process_event_hydration_and_status_client_design.md"
---

# ADR 0006: `GameProcessEvent` Control-Plane DTO and Lifecycle Hydration

## 1. Context and Problem Statement

`ed-telemetry` `v1.2.0+` introduces host-side OS process monitoring (`GameProcessMonitor`) exposed over two channels:

1. **Push (SSE):** `telemetry.lifecycle` frames with inner `"event": "GameProcessStateChanged"` on `GET /api/v1/events/stream`.
2. **Pull (REST):** Point-in-time snapshot on `GET /api/v1/system/game-process`.

In the Elite Dangerous client fleet, `ed-client-core` is the sole owner of non-game transport/daemon control-plane DTOs (`StreamConnectedEvent`, `FileDeltaEvent`, `TelemetryAuditEvent` per ADR 0005). Without `GameProcessEvent` support in `ed-client-core`, `telemetry.lifecycle` SSE frames would fail game-data hydration and be dropped, and downstream clients (`ed-event-client`, `ed-state-client`) would have no typed contract for initial startup status queries.

---

## 2. Decision

1. **Add Frozen `GameProcessEvent` DTO in `ed_client_core.control`:**
   - Fields: `state: str`, `is_running: bool`, `pid: int | None = None`, `process_name: str | None = None`, `started_at_utc: str | None = None`, `last_telemetry_at_utc: str | None = None`, `exit_reason: str | None = None`, `previous_state: str | None = None`, `timestamp: str = ""`.
   - Include `GameProcessEvent` in the `ControlFrame` union and re-export it from `ed_client_core.__init__`.
2. **Hydrate `telemetry.lifecycle` in `hydrate_control_frame()`:**
   - Unwrap `raw` via `unwrap_envelope(raw)` when `raw.get("topic") == "telemetry.lifecycle"` and construct `GameProcessEvent` when `state` (`str`) and `is_running` (`bool`) are present.
   - Add `"telemetry.lifecycle"` to the malformed control-frame skip set in `HydratedStream.__aiter__()` so corrupt lifecycle frames never fall through to `hydrate_frame()`.
3. **Expose `HydratedStream.get_game_process_status()`:**
   - Provide an async pull method on `HydratedStream` that calls `GET /api/v1/system/game-process` via `ed-transport` (`AsyncTransportClient.get_async`) and hydrates the JSON body into `GameProcessEvent | None`.

---

## 3. Consequences

- `ed-event-client` and `ed-state-client` gain a single, strongly typed `GameProcessEvent` contract without adding any dependency on `ed-schema` or `ed-telemetry`.
- Control-plane frames remain strictly decoupled from `ed-models` game-data models (`JournalEvent`, `StatusTelemetry`).
- Zero new runtime dependencies added to `ed-client-core`.
