---
title: "Use-Case Specification: UC-07 Filter Historical Replay Frames Across Reconnects"
use_case_id: "UC-07"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Downstream Client Package (ed-state-client / ed-event-client)"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-07 Filter Historical Replay Frames Across Reconnects

## 1. Brief Description

A downstream client uses `HistoricalFrameFilter` (either directly or automatically via `HydratedStream`) to drop stale telemetry frames emitted before the active session start timestamp, preventing historical journal replays from polluting state snapshots or re-firing event callbacks after a stream reconnect.

---

## 2. Actors

- **Primary Actor:** Downstream Client Package (`ed-state-client` or `ed-event-client`).

---

## 3. Pre-conditions

1. `HistoricalFrameFilter` is instantiated with `enabled=True` and an explicit ISO-8601 `since_timestamp` (or defaults to `datetime.now(UTC)` at construction time).

---

## 4. Basic Flow (Main Success Scenario)

1. The caller passes an inbound raw frame dictionary to `HistoricalFrameFilter.should_accept(frame)`.
2. `HistoricalFrameFilter` extracts the frame's timestamp via `extract_frame_timestamp(frame)` (checking top-level `"timestamp"` first, then nested unwrapped payload `"timestamp"`).
3. `HistoricalFrameFilter` parses both the frame timestamp and `since_timestamp` into timezone-aware UTC `datetime` objects (`RISK-14`).
4. If `frame_dt < since_dt`, `should_accept()` returns `False` (frame is dropped as historical replay).
5. If `frame_dt >= since_dt`, `should_accept()` returns `True` (live frame is accepted for hydration).

---

## 5. Alternative Flows (Extensions)

- **1a. Explicit History Replay Mode (`enabled=False`):**
  1. The caller configures `HistoricalFrameFilter(enabled=False)` (or `StreamConfig(filter_historical=False)`).
  2. `should_accept(frame)` immediately returns `True` for all frames without timestamp inspection.
- **2a. Frame Contains No Timestamp:**
  1. Neither the outer envelope nor the unwrapped payload includes a `"timestamp"` field.
  2. `should_accept(frame)` returns `True` so live non-timestamped frames are not silently lost.
- **3a. Mixed ISO-8601 Timezone Suffixes or Unparseable Timestamp (`RISK-14`):**
  1. One timestamp uses `"Z"` and the other uses `"+00:00"` (or a numeric offset).
  2. UTC `datetime` normalization compares the true instants accurately instead of raw ASCII strings.
  3. If the frame timestamp string is malformed and cannot be parsed, `should_accept()` returns `True` (fail-open) rather than crashing the stream.

---

## 6. Post-conditions

- **Success Guarantee:** Replayed frames predating `since_timestamp` are deterministically dropped across reconnects, while live frames with valid or missing timestamps pass through cleanly.
- **Minimal Guarantee:** Malformed or mixed-format timestamps never crash the ingestion pipeline.
