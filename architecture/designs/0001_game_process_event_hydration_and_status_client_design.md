---
title: "SDD 0001: `GameProcessEvent` Hydration and Status Client Design (`ed-client-core`)"
tags: ["sdd", "architecture", "ed-client-core", "control-plane", "game-process"]
created_at: "2026-12-17"
last_updated_at: "2026-12-17"
traceability:
  adrs:
    - "../adr/0006_game_process_control_plane_dto_and_lifecycle_hydration.md"
---

# SDD 0001: `GameProcessEvent` Hydration and Status Client Design (`ed-client-core`)

## 1. Executive Summary

This Software Design Document specifies the exact data structure, hydration rules, REST query method, and test matrix for adding `GameProcessEvent` to `ed-client-core`.

---

## 2. Module Changes (`src/ed_client_core/`)

1. **`src/ed_client_core/control.py`:**
   - Add `@dataclass(frozen=True) class GameProcessEvent`:
     - `state: str`
     - `is_running: bool`
     - `pid: int | None = None`
     - `process_name: str | None = None`
     - `started_at_utc: str | None = None`
     - `last_telemetry_at_utc: str | None = None`
     - `exit_reason: str | None = None`
     - `previous_state: str | None = None`
     - `timestamp: str = ""`
   - Update `type ControlFrame = StreamConnectedEvent | FileDeltaEvent | TelemetryAuditEvent | GameProcessEvent`.
   - Add helper `hydrate_game_process_payload(inner: Mapping[str, Any], *, fallback_timestamp: str = "") -> GameProcessEvent | None` shared by both SSE `hydrate_control_frame()` and REST `get_game_process_status()`.
   - In `hydrate_control_frame(raw)`: when `raw.get("topic") == "telemetry.lifecycle"`, unwrap via `unwrap_envelope(raw)` and delegate to `hydrate_game_process_payload()`.
2. **`src/ed_client_core/stream.py`:**
   - Add `"telemetry.lifecycle"` to the malformed control-frame skip set in `HydratedStream.__aiter__()`.
   - Add `async def get_game_process_status(self, *, endpoint: str = "/api/v1/system/game-process") -> GameProcessEvent | None` on `HydratedStream`:
     - Uses `self._owned_client` (or initializes one via `create_async_transport_client(default_headers=self._build_default_headers())`).
     - Calls `await client.get_async(url)`.
     - If `resp.is_success`, parses `unwrap_envelope(resp.text)` and returns `hydrate_game_process_payload(parsed)`.
     - Returns `None` cleanly on non-2xx responses or malformed JSON.
3. **`src/ed_client_core/__init__.py`:**
   - Export `GameProcessEvent` in `__all__`.

---

## 3. Verification Plan (`tests/test_game_process_control.py`)

1. **SSE Hydration:** Valid `telemetry.lifecycle` envelope with stringified JSON `payload` hydrates to `GameProcessEvent` with all fields preserved.
2. **Malformed Frame Guard:** Malformed `telemetry.lifecycle` frame (invalid JSON or missing `state`/`is_running`) returns `None` from `hydrate_control_frame()` and is skipped cleanly by `HydratedStream.__aiter__()`.
3. **Stream Pass-Through:** `HydratedStream` yields `GameProcessEvent` directly from an injected fake raw stream without historical timestamp filtering dropping it.
4. **REST Status Query:** `HydratedStream.get_game_process_status()` parses a `200 OK` response from `/api/v1/system/game-process` into `GameProcessEvent` and returns `None` on HTTP `503`.
5. **Quality Gates:** `pytest`, `ruff check`, `mypy` all pass with zero warnings.
