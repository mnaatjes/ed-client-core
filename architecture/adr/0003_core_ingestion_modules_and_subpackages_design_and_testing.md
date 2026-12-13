---
title: "ADR-0003: Design, Scope Boundaries, and Offline Unit Testing of Core Ingestion Modules and Subpackages"
adr_id: "ADR-0003"
status: "accepted"
authors: ["@mnaatjes"]
tags: ["architecture", "adr", "madr", "envelope", "hydrator", "filters", "stream", "testing", "ed-client-core"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
related_rfcs:
  - "architecture/rfcs/0002_core_ingestion_pipeline_processes.md"
related_use_cases:
  - "architecture/use-cases/UC-03_inject_protocol_fake_for_unit_testing.md"
  - "architecture/use-cases/UC-05_consume_hydrated_telemetry_stream.md"
  - "architecture/use-cases/UC-06_hydrate_single_telemetry_snapshot_payload.md"
  - "architecture/use-cases/UC-07_filter_historical_replay_frames.md"
supersedes: []
---

# ADR-0003: Design, Scope Boundaries, and Offline Unit Testing of Core Ingestion Modules and Subpackages

## 1. Context and Problem Statement

`RFC-0002` and `UC-05`–`UC-07` define the shared ingestion processes (Stages 3–5 plus stream orchestration) migrating into `ed-client-core`. To prevent scope creep (`RISK-16`), malformed-frame crashes (`RISK-13`), timezone bugs (`RISK-14`), and routing ambiguity (`RISK-15`), each Module and Subpackage requires a frozen **scope boundary** (explicit in-scope vs. out-of-scope rules) and a **comprehensive offline unit-test matrix** before implementation begins.

---

## 2. Decision Drivers

1. **Strict Single Responsibility per Module/Subpackage:** No module may exceed its RFC-0002 boundary or leak into state reduction, deduplication, or callback dispatch.
2. **100% Offline Unit-Test Verification (`UC-03`):** Every module and subpackage must be thoroughly tested under `tests/unit/` with the autouse socket-blocking guard active.
3. **Zero Unhandled Malformed-Frame Crashes (`RISK-12`, `RISK-13`):** Every parser and stream boundary must be tested against corrupt, partial, and unknown payloads.

---

## 3. Considered Options

1. **Option 1: 4 Flat Modules (`envelope.py`, `filters.py`, `protocols.py`, `stream.py`) + 1 Package-by-Feature Subpackage (`hydrator/`) with Dedicated Per-Module Unit Test Suites** *(Recommended)*
   - Matches RFC-0002 Option A; keeps every file under 150 SLOC and pairs each component 1:1 with focused offline unit tests.
2. **Option 2: Single Flat `hydrator.py` Module + Combined Test File**
   - Lower cohesion across `Status.json` bitmasks and Journal event schemas; harder to maintain as Frontier schemas evolve.

---

## 4. Decision Outcome

**Chosen Option:** **Option 1 — 4 Flat Modules + `hydrator/` Subpackage with Dedicated Per-Module Offline Unit Test Suites.**

### 4.1 Module & Subpackage Design, Scope Boundaries, and Test Matrices

#### 1. `src/ed_client_core/envelope.py` (Flat Module, ~50–80 SLOC)
- **In-Scope:**
  - `unwrap_envelope(raw: Mapping[str, Any] | str) -> dict[str, Any] | None` (precedence: `"raw_payload"` $\to$ `"payload_json"` $\to$ `"payload"` $\to$ plain mapping; JSON string decoding; safe `None` on malformed input).
  - `extract_frame_timestamp(raw: Mapping[str, Any]) -> str | None` (outer `"timestamp"` first, falling back to unwrapped payload `"timestamp"`).
- **Strictly Out-of-Scope:** `ed-models` construction, timestamp comparison, or network I/O.
- **Required Unit Tests (`tests/unit/test_envelope.py`):**
  1. Unwraps `"raw_payload"`, `"payload_json"`, and `"payload"` JSON strings accurately (`RISK-12`).
  2. Verifies key precedence when multiple wrapper keys exist.
  3. Passes through plain unwrapped `dict` and decodes top-level JSON `str`.
  4. Returns `None` cleanly on malformed JSON, JSON lists/primitives, or non-mapping inputs (`RISK-13`).
  5. Extracts outer `"timestamp"`, falls back to nested payload `"timestamp"`, and returns `None` when absent.

#### 2. `src/ed_client_core/hydrator/` (Package-by-Feature Subpackage, ~160–200 SLOC)
- **Internal Structure:**
  - `_status.py` (~80–100 SLOC): `hydrate_status(raw) -> StatusTelemetry | None` (64-bit `StatusFlags`/`StatusFlags2`, 3-tuple `Pips`, `FuelMain`/`FuelReservoir`, `Cargo`, `LegalState`, optional coordinates/body, `Destination` in `additional_fields`).
  - `_journal.py` (~35–50 SLOC): `hydrate_journal_event(raw) -> JournalEvent | None` (requires non-empty `"event"` key, delegates to `ed_models.parse_journal_event(data)`).
  - `_router.py` (~30–40 SLOC): `hydrate_frame(raw) -> StatusTelemetry | JournalEvent | None` (routes `"event" == "Status"` or `"Flags"`-bearing status dicts to `hydrate_status`; routes non-Status `"event"` dicts to `hydrate_journal_event`).
  - `__init__.py` (~20 SLOC): Zero-logic subpackage facade re-exporting `hydrate_frame`, `hydrate_journal_event`, `hydrate_status` with sorted `__all__`.
- **Strictly Out-of-Scope:** Mutex invariant gating (`validate_mutex_invariants`), state reduction, or network I/O.
- **Required Unit Tests:**
  - `tests/unit/test_hydrator_status.py`: Full `Status.json` payload (all fields + `Destination`), minimal payload verifying defaults (`Pips=(4,4,4)`, `LegalState="Clean"`, `Fuel=0.0`), 64-bit `Flags`/`Flags2` bitmask decoding, wrapped `"raw_payload"`/`"payload"` inputs, malformed JSON $\to$ `None`.
  - `tests/unit/test_hydrator_journal.py`: Known Frontier journal events (e.g., `FSDJump`, `Docked`, `Loadout`), wrapped `"payload_json"`/`"payload"` inputs, missing `"event"` key $\to$ `None`, malformed JSON $\to$ `None`, unknown/corrupt event payload safe handling (`RISK-13`).
  - `tests/unit/test_hydrator_router.py`: Routing matrix proving `"event": "Status"` + `"Flags"` routes to `StatusTelemetry` (`RISK-15`), `"Flags"`-only routes to `StatusTelemetry`, standard journal event routes to `JournalEvent`, and unrecognized/empty dict returns `None`.

#### 3. `src/ed_client_core/filters.py` (Flat Module, ~50–70 SLOC)
- **In-Scope:**
  - `HistoricalFrameFilter(since_timestamp: str | None = None, enabled: bool = True)` with `should_accept(frame: Mapping[str, Any]) -> bool`.
  - Normalizes both `since_timestamp` and extracted frame timestamps to timezone-aware UTC `datetime` via `datetime.fromisoformat(...)` (`RISK-14`).
- **Strictly Out-of-Scope:** Deduplication UUID/hash caches (belongs to `ed-event-client`), state storage, or network I/O.
- **Required Unit Tests (`tests/unit/test_filters.py`):**
  1. Drops frames where `frame_dt < since_dt` and accepts frames where `frame_dt >= since_dt` (`UC-07`).
  2. Normalizes mixed ISO-8601 suffixes (`"2026-12-13T12:00:00Z"` vs `"2026-12-13T12:00:00+00:00"` and non-UTC offsets) accurately (`RISK-14`).
  3. Accepts all frames when `enabled=False` (explicit history replay mode).
  4. Fail-open (`True`) when frame has no timestamp or an unparseable timestamp string.
  5. Extracts timestamps from both outer envelopes and nested wrapped payloads.

#### 4. `src/ed_client_core/protocols.py` & `src/ed_client_core/stream.py` (Flat Modules, ~30 + ~100 SLOC)
- **In-Scope:**
  - `protocols.py`: PEP 544 `RawFrameStreamProtocol` defining `open_stream(endpoint, topic) -> AsyncIterator[Mapping[str, Any]]`.
  - `stream.py`: Frozen `StreamConfig` dataclass and `HydratedStream` async context manager / PEP 525 async iterator composing `ed-transport` (default) or injected `RawFrameStreamProtocol` $\to$ `HistoricalFrameFilter` $\to$ `hydrate_frame()`, with per-frame fault isolation (log + skip) and clean `async with` teardown.
- **Strictly Out-of-Scope:** Callback registration (`@on`), subscriber registries, state snapshots, or initial REST `GET /api/v1/state` seeding orchestration.
- **Required Unit Tests (`tests/unit/test_stream.py`):**
  1. End-to-end offline stream consumption using an in-memory `RawFrameStreamProtocol` fake (`UC-03`, `UC-05`), verifying yielded `StatusTelemetry` and `JournalEvent` sequence.
  2. Verifies historical replay frames are dropped before hydration when `filter_historical=True`, and yielded when `filter_historical=False`.
  3. Verifies malformed JSON frames and hydration exceptions are logged and skipped without terminating the `AsyncIterator` loop (`RISK-13`).
  4. Verifies `async with HydratedStream(...)` cleanly exits and closes underlying stream resources.
  5. Verifies `mypy --strict` accepts the in-memory fake against `RawFrameStreamProtocol` (PEP 544).

---

### 4.2 Consequences

#### Positive Consequences
- **100% Offline, Sub-Second Test Execution:** Every risk (`RISK-12`–`RISK-17`) and use-case (`UC-05`–`UC-07`) has deterministic unit test coverage with zero network dependencies.
- **Strict Scope Containment:** Every module stays well under the 400/200 SLOC caps enforced by `test_topology.py`.

#### Negative Consequences
- **Per-Module Test Files:** Maintaining 6 unit test modules requires disciplined fixture reuse, though each file remains small and isolated.

---

## 5. Validation & Touchpoints (Process 2 PR Scope)

1. `src/ed_client_core/envelope.py` + `tests/unit/test_envelope.py`
2. `src/ed_client_core/hydrator/{__init__.py, _status.py, _journal.py, _router.py}` + `tests/unit/test_hydrator_{status,journal,router}.py`
3. `src/ed_client_core/filters.py` + `tests/unit/test_filters.py`
4. `src/ed_client_core/protocols.py` + `src/ed_client_core/stream.py` + `tests/unit/test_stream.py`
5. Full gate verification via `.venv/bin/python scripts/verify.py`.
