---
title: "ADR-0005: Typed Control-Plane DTOs and Inner Game-Timestamp Historical Filtering"
tags: ["architecture", "adr", "madr", "control-plane", "historical-filter", "ed-client-core"]
created_at: "2026-12-14"
last_updated_at: "2026-12-14"
status: "accepted"
---

# ADR-0005: Typed Control-Plane DTOs and Inner Game-Timestamp Historical Filtering

- **Status:** `accepted`
- **Date:** 2026-12-14
- **Deciders:** Repository Owner (`mnaatjes`), Engineering Architecture Agent
- **Target Release:** `v0.2.0`
- **Related Documents:**
  - `architecture/rfcs/0002_core_ingestion_pipeline_processes.md`
  - `architecture/adr/0003_core_ingestion_modules_and_subpackages_design_and_testing.md`
  - `architecture/adr/0004_top_level_facade_exposure_and_ux_verification.md`

---

## 1. Context and Problem Statement

Live LAN smoke testing of `ed-client-core` (`v0.1.0`) via `ed-event-client` (`v0.1.0`) against `ed-telemetry` (`v1.0.7`) revealed two defects in stream ingestion:

1. **Control-Plane Frame Leakage:** `ed-telemetry` multiplexes 3 non-game control-plane frame categories onto every SSE endpoint (`/api/v1/stream`, `/api/v1/events/stream`, `/api/v1/journal/stream`):
   - SSE handshake: `{"event": "connected"}`
   - Companion/journal claim-check pointers: `topic: "telemetry.file_delta"`
   - Watcher lifecycle & hiccup audits: `topic: "telemetry.audit"` (`WatcherAuditAction` transitions such as `line_quarantined`, `retry_backoff`, `part_rollover`, `selected`)

   In `v0.1.0`, `{"event": "connected"}` fell through `hydrate_journal_event()` and was emitted as a synthetic `JournalEvent(timestamp='', event='connected')`, polluting downstream gameplay subscribers. Meanwhile, `telemetry.audit` and `telemetry.file_delta` had no typed representation for apps that want chronological watcher diagnostics or connection-link status lights.

2. **Historical Filter Bypass on Server-Wrapped Bursts:** `ed-telemetry` wraps each game event in an outer SSE envelope whose `timestamp` is the *server emission time* (`00:00:59Z`), while the inner JSON payload carries the actual *game event timestamp* (`23:58:15Z`). Because `extract_frame_timestamp()` checked the outer `timestamp` first, `HistoricalFrameFilter` treated historical journal replay bursts as brand-new frames even when `filter_historical=True`.

---

## 2. Decision Drivers

- **Zero Pollution of `ed-models`:** Control-plane DTOs model `ed-telemetry` daemon signals, not *Elite Dangerous* game mechanics; they must **not** inherit from `JournalEvent` or live in `ed-models`.
- **Chronological Observability:** Downstream clients (e.g., `ed-event-client` HUDs) should be able to opt in to typed connection, file-delta, and watcher-audit events in exact arrival order without affecting `@client.on(JournalEvent)` subscribers.
- **Accurate Historical Filtering:** `filter_historical=True` must compare against the inner game-event `timestamp` when present, while always passing live control-plane signals (`StreamConnectedEvent`, `TelemetryAuditEvent`, `FileDeltaEvent`).
- **Flat Modular Core Budget:** Preserve `ed-client-core` RFC-0001 flat modular invariants (concise single-responsibility module + curated Top-Level Facade).

---

## 3. Considered Options

### Option A: Drop All Non-Game Frames Silently and Log Audits

- **Rejected:** Prevents UI/HUD consumers from programmatically reacting to `StreamConnectedEvent` (instant green link indicator), `FileDeltaEvent` (companion file refresh trigger), or `TelemetryAuditEvent` (chronological watcher hiccup alert).

### Option B: First-Class Frozen Control-Plane DTOs in `ed_client_core.control` + Inner-First Timestamp Extraction (Recommended)

- Add a focused flat module `src/ed_client_core/control.py` defining 3 frozen dataclasses (none inheriting from `JournalEvent`):
  1. `StreamConnectedEvent(timestamp: str = "")` — hydrated from `{"event": "connected"}`.
  2. `FileDeltaEvent(target: str, action: str, raw_hash: str, timestamp: str)` — hydrated from `topic == "telemetry.file_delta"`.
  3. `TelemetryAuditEvent(timestamp: str, action: str, target_path: str, detail: str = "")` — hydrated from `topic == "telemetry.audit"`.
- Update `HydratedStream` (`stream.py`) to inspect incoming raw frames for control-plane signals **before** historical filtering and game-event hydration:
  - Control-plane frames hydrate directly into `StreamConnectedEvent | FileDeltaEvent | TelemetryAuditEvent` and bypass `HistoricalFrameFilter` (always delivered live).
  - Game-data frames (`telemetry.journal`, `telemetry.status`, `telemetry.snapshot`, or unwrapped frames) pass through `HistoricalFrameFilter` and `hydrate_frame()` as before.
- Update `extract_frame_timestamp()` in `envelope.py` to check the **inner unwrapped payload's `timestamp` first**, falling back to the outer envelope `timestamp` only when the inner timestamp is missing or blank.
- Re-export `FileDeltaEvent`, `StreamConnectedEvent`, and `TelemetryAuditEvent` from `ed_client_core/__init__.py` (updating the Top-Level Facade `__all__` from 9 to 12 curated symbols).

---

## 4. Decision Outcome

**Chosen Option:** **Option B — First-Class Frozen Control-Plane DTOs + Inner-First Timestamp Extraction.**

### Consequences

#### Positive Consequences
- **Zero `JournalEvent` Leakage:** `{"event": "connected"}` can never masquerade as a `JournalEvent`.
- **Accurate `filter_historical=True`:** Pre-connection journal bursts carrying fresh outer server timestamps are cleanly suppressed using their inner game timestamps.
- **Chronological Opt-In Control Plane:** Both `ed-event-client` and future `ed-state-client` receive strongly-typed control-plane DTOs from one canonical ingestion layer.

#### Negative Consequences
- **Minor Breaking Change to `HydratedStream` Return Union (`v0.2.0`):** `HydratedStream` now yields `StatusTelemetry | JournalEvent | StreamConnectedEvent | FileDeltaEvent | TelemetryAuditEvent` instead of `StatusTelemetry | JournalEvent`, justifying a minor version bump (`v0.1.0` → `v0.2.0`).

---

## 5. Implementation & Test Touchpoints (Upon Approval)

1. `src/ed_client_core/control.py` *(Create)* — Define `StreamConnectedEvent`, `FileDeltaEvent`, `TelemetryAuditEvent`, and `hydrate_control_frame()`.
2. `src/ed_client_core/envelope.py` *(Modify)* — Update `extract_frame_timestamp()` to prefer inner unwrapped `timestamp` over outer envelope `timestamp`.
3. `src/ed_client_core/stream.py` *(Modify)* — Route control frames via `hydrate_control_frame()` prior to `HistoricalFrameFilter` and expand `HydratedStream` yield union.
4. `src/ed_client_core/__init__.py` *(Modify)* — Re-export `FileDeltaEvent`, `StreamConnectedEvent`, and `TelemetryAuditEvent` in sorted `__all__`.
5. `tests/unit/` *(Modify/Create)* — Add offline unit tests covering all 3 control DTOs, inner-vs-outer timestamp historical filtering, and zero `JournalEvent` leakage; verify `scripts/verify.py` passes and bump to `v0.2.0`.
