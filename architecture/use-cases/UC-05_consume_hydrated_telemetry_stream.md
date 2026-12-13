---
title: "Use-Case Specification: UC-05 Consume Live Hydrated Telemetry Stream"
use_case_id: "UC-05"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Downstream Client Package (ed-state-client / ed-event-client)"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-05 Consume Live Hydrated Telemetry Stream

## 1. Brief Description

A downstream client package (`ed-state-client` or `ed-event-client`) opens a persistent telemetry stream through `ed-client-core`'s Top-Level Facade (`HydratedStream`) and iterates via `async for` (PEP 525) to receive unwrapped, historically filtered, strongly-typed `StatusTelemetry | JournalEvent` items with pull-paced backpressure.

---

## 2. Actors

- **Primary Actor:** Downstream Client Package (`ed-state-client` or `ed-event-client`).
- **Supporting Actors:** Upstream Telemetry Daemon (`ed-telemetry` via `ed-transport`), `ed-models` Schema Contract.

---

## 3. Pre-conditions

1. The Downstream Client has constructed a valid `StreamConfig` (specifying `base_url`, optional `endpoint`, `topic`, `filter_historical`, and `since_timestamp`).
2. Either `ed-telemetry` is reachable at `base_url` (production) or a PEP 544 `RawFrameStreamProtocol` fake is injected (offline unit tests per `UC-03`).

---

## 4. Basic Flow (Main Success Scenario)

1. The Downstream Client imports `HydratedStream` and `StreamConfig` from `ed_client_core`.
2. The Downstream Client enters `async with HydratedStream(config) as stream:`.
3. `HydratedStream` opens the underlying raw frame stream via `ed-transport` (or the injected `RawFrameStreamProtocol`).
4. For each inbound raw frame, `HydratedStream` applies `HistoricalFrameFilter.should_accept(frame)`.
5. For accepted frames, `HydratedStream` calls `hydrate_frame(frame)` to unwrap the transport envelope and construct a typed `StatusTelemetry` or `JournalEvent`.
6. `HydratedStream` yields the typed object to the Downstream Client's `async for item in stream:` loop, pausing until the client pulls the next item (PEP 525 backpressure).
7. When the Downstream Client exits the `async with` block, `HydratedStream` cleanly closes underlying stream resources.

---

## 5. Alternative Flows (Extensions)

- **4a. Historical Replay Frame Detected (`UC-07`):**
  1. `HistoricalFrameFilter.should_accept(frame)` returns `False` because `frame_ts < since_timestamp`.
  2. `HydratedStream` silently discards the frame and awaits the next inbound frame without yielding.
- **5a. Malformed Frame or Unknown Event Schema (`RISK-12`, `RISK-13`):**
  1. `hydrate_frame(frame)` returns `None` or raises an unexpected deserialization error.
  2. `HydratedStream` logs a diagnostic warning via `logging.getLogger(__name__)`, skips the frame, and continues iterating without crashing the stream.
- **2a. Offline Unit-Test Execution (`UC-03`):**
  1. The caller injects an in-memory `RawFrameStreamProtocol` fake into `HydratedStream(config, raw_stream=fake)`.
  2. `HydratedStream` bypasses `ed-transport` and executes Steps 4–6 deterministically with zero network I/O.

---

## 6. Post-conditions

- **Success Guarantee:** The Downstream Client receives a continuous, strongly-typed stream of `StatusTelemetry | JournalEvent` items with zero duplicated envelope/hydration/filtering code and zero state retained inside `ed-client-core` (`RISK-16`).
- **Minimal Guarantee:** Malformed frames never crash the stream; stream resources are released cleanly on exit or cancellation.
