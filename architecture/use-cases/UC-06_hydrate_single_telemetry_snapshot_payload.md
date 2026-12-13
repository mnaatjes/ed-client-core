---
title: "Use-Case Specification: UC-06 Hydrate Single Telemetry Payload (Snapshot / Seed)"
use_case_id: "UC-06"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Downstream Client Package (ed-state-client)"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-06 Hydrate Single Telemetry Payload (Snapshot / Seed)

## 1. Brief Description

A downstream client (such as `ed-state-client` performing Initial State Seeding from `GET /api/v1/state` or `GET /api/v1/status`) invokes `ed-client-core`'s pure hydration primitives (`hydrate_status`, `hydrate_journal_event`, or `hydrate_frame`) to convert a single raw JSON string or wrapped dictionary into a typed `ed-models` dataclass without opening a live SSE stream.

---

## 2. Actors

- **Primary Actor:** Downstream Client Package (`ed-state-client`).
- **Supporting Actors:** `ed-models` Schema Contract.

---

## 3. Pre-conditions

1. The Downstream Client holds a raw JSON string or dictionary payload (either wrapped in an `ed-telemetry` envelope with `"raw_payload"`, `"payload_json"`, or `"payload"`, or already unwrapped).

---

## 4. Basic Flow (Main Success Scenario)

1. The Downstream Client imports `hydrate_status`, `hydrate_journal_event`, or `hydrate_frame` from `ed_client_core`.
2. The Downstream Client invokes the pure function with the raw payload.
3. `ed-client-core` calls `unwrap_envelope(raw)` to extract the inner JSON dictionary regardless of wrapper key.
4. For `Status.json` payloads, `hydrator/_status.py` unpacks 64-bit `Flags`/`Flags2` bitmasks, 3-tuple `Pips`, `Fuel`, coordinates, and `Destination` into `ed_models.StatusTelemetry`.
5. For Journal event payloads, `hydrator/_journal.py` validates `"event"` presence and delegates to `ed_models.parse_journal_event(data)` to construct `ed_models.JournalEvent`.
6. The function returns the immutable typed dataclass synchronously with zero network I/O and zero side effects.

---

## 5. Alternative Flows (Extensions)

- **3a. Unwrapped Plain Dictionary Provided:**
  1. No wrapper key (`"raw_payload"`, `"payload_json"`, `"payload"`) is present in the input mapping.
  2. `unwrap_envelope(raw)` returns a shallow copy of the mapping directly.
  3. Flow resumes at Step 4.
- **3b. Malformed JSON or Missing Required Keys (`RISK-12`, `RISK-13`):**
  1. JSON parsing fails or required fields (`"event"` for journal, valid mapping for status) are absent.
  2. The function returns `None` cleanly without raising an unhandled exception.
- **4a. Ambiguous `"event": "Status"` + `"Flags"` Payload (`RISK-15`):**
  1. `hydrate_frame(raw)` receives a payload containing both `"event": "Status"` and `"Flags"`.
  2. `hydrator/_router.py` explicitly routes `"event" == "Status"` to `hydrate_status()` rather than `parse_journal_event()`.

---

## 6. Post-conditions

- **Success Guarantee:** The Downstream Client receives a strongly-typed `StatusTelemetry` or `JournalEvent` instance (or `None` on invalid input) through an idempotent, pure function call.
- **Minimal Guarantee:** Invalid inputs never mutate state or raise uncaught parse crashes.
