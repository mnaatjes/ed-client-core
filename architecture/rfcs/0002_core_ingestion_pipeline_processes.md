---
title: "RFC-0002: Core Ingestion Pipeline Processes (Envelope Unwrapping, Domain Hydration, Historical Filtering, and Stream Integration)"
rfc_id: "RFC-0002"
status: "draft"
authors: ["@mnaatjes"]
tags: ["architecture", "rfc", "ingestion", "envelope", "hydrator", "filters", "stream", "ed-client-core"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
related_rfcs: ["architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md"]
related_adrs: ["architecture/adr/0001_flat_modular_packaging_and_automated_governance_ci.md"]
---

# RFC-0002: Core Ingestion Pipeline Processes (Envelope Unwrapping, Domain Hydration, Historical Filtering, and Stream Integration)

## 1. Summary & Context

`ed-fleet-client/architecture/notes/cross_client_shared_and_redundant_processes.md` identified **3 shared ingestion stages** required by both `ed-state-client` (**Scoreboard / Pull**) and `ed-event-client` (**Doorbell / Push**) that are absent from `ed-transport` and `ed-models`:

- **Stage 3 — Envelope Unwrapping:** Extracting nested JSON payloads (`"raw_payload"`, `"payload_json"`, `"payload"`) from `ed-telemetry` SSE/topic wrappers.
- **Stage 4 — Domain Hydration:** Converting unwrapped raw dictionaries and 64-bit status bitmasks into typed `ed-models` dataclasses (`StatusTelemetry`, `JournalEvent`).
- **Stage 5 — Historical Frame Filtering:** Dropping replayed frames where `timestamp < session_start`.

Currently in `ed-fleet-client`, Envelope Unwrapping is duplicated across three separate functions (`hydrate_status`, `hydrate_journal_event`, and `_extract_frame_timestamp` in `monitor.py`), and `StreamMonitor` mixes transport polling with callback fanout.

This RFC specifies the **business logic, PEP 508 dependencies, Module vs. Subpackage directory topology, integration seam (`protocols.py` + `stream.py`), Top-Level Facade exports, invariants, and ADR-0001 compliance** for implementing these processes inside `ed-client-core`.

---

## 2. Process-by-Process Business Logic & Topology

### 2.1 Process A: Envelope Unwrapping (`envelope.py` — Module)

- **Topology Decision:** **Single Module** (`src/ed_client_core/envelope.py`, ~50–80 SLOC, well below the 400-line promotion cap). Single cohesive responsibility and uniform JSON-dict input mechanics.
- **Dependencies:** Python stdlib only (`json`, `collections.abc.Mapping`). Zero third-party or network imports.
- **Business Logic:**
  - `unwrap_envelope(raw: Mapping[str, Any] | str) -> dict[str, Any] | None`:
    1. If `raw` is a `str`, parse via `json.loads(raw)`; return `None` on `JSONDecodeError` or non-dict result.
    2. If `raw` is a `Mapping`, inspect wrapper keys in precedence order: `"raw_payload"` $\to$ `"payload_json"` $\to$ `"payload"`.
    3. If the matched key holds a `str`, parse via `json.loads(...)`; if it holds a `Mapping`, copy to `dict`; otherwise pass through `dict(raw)`.
    4. Return `None` on malformed JSON or non-mapping input—never raise unhandled parse exceptions.
  - `extract_frame_timestamp(raw: Mapping[str, Any]) -> str | None`:
    - Checks top-level `"timestamp"` first; falls back to `"timestamp"` inside `unwrap_envelope(raw)`.

---

### 2.2 Process B: Domain Hydration (`hydrator/` — Subpackage)

- **Topology Decision:** **Promoted Subpackage** (`src/ed_client_core/hydrator/{__init__.py, _status.py, _journal.py}`, ~160–200 SLOC total).
- **Justification (RFC-0001 Section 2.3 Promotion Triggers #2 & #3):**
  - **Divergent Input/Parsing Mechanics:** `Status.json` (64-bit bitmasks, 3-tuple pips, nested `Fuel` dict, nullable orbital coordinates) and Frontier Journal events (285+ named event schemas dispatched by `"event"` key) use completely different parsing mechanics.
  - **Independent Reasons to Change:** Frontier status flag changes touch only `_status.py`; new journal event schemas touch only `_journal.py`.
- **Dependencies:** `ed-models` (direct PEP 508 dependency) + internal `ed_client_core.envelope`. Zero network/transport imports (strictly pure leaf subpackage).
- **Business Logic:**
  - `hydrator/_status.py` (~80–100 SLOC):
    - `hydrate_status(raw: Mapping[str, Any] | str) -> StatusTelemetry | None`
    - Calls `unwrap_envelope(raw)`. Extracts `Flags` $\to$ `StatusFlags`, `Flags2` $\to$ `StatusFlags2`, 3-tuple `Pips` (default `(4, 4, 4)`), `Fuel.FuelMain`, `Fuel.FuelReservoir`, `Cargo`, `LegalState` (default `"Clean"`), optional `Latitude`, `Longitude`, `Altitude`, `Heading`, `PlanetRadius`, `BodyName`, and `Destination` (stored in `additional_fields`). Returns `ed_models.StatusTelemetry`.
  - `hydrator/_journal.py` (~35–50 SLOC):
    - `hydrate_journal_event(raw: Mapping[str, Any] | str) -> JournalEvent | None`
    - Calls `unwrap_envelope(raw)`. Verifies `"event"` key is present and non-empty, then dispatches to `ed_models.parse_journal_event(data)`. Returns `None` if absent or unparseable.
  - `hydrator/__init__.py` (~30 SLOC — Subpackage Facade):
    - Re-exports `hydrate_status as hydrate_status` and `hydrate_journal_event as hydrate_journal_event`, plus exposes a unified router `hydrate_frame(raw: Mapping[str, Any] | str) -> StatusTelemetry | JournalEvent | None` (routes to `hydrate_journal_event` when `"event"` is present and not `"Status"`, otherwise `hydrate_status` when `"Flags"` is present). Declares sorted `__all__`.

---

### 2.3 Process C: Historical Frame Filtering (`filters.py` — Module)

- **Topology Decision:** **Single Module** (`src/ed_client_core/filters.py`, ~50–70 SLOC). Single cohesive responsibility.
- **Dependencies:** Python stdlib (`datetime`, `collections.abc.Mapping`) + internal `ed_client_core.envelope` (`extract_frame_timestamp`). Zero third-party or network imports.
- **Business Logic:**
  - `HistoricalFrameFilter`:
    - Configured with `since_timestamp: str | None = None` (defaults to `datetime.now(UTC).isoformat()` on initialization) and `enabled: bool = True`.
    - `should_accept(frame: Mapping[str, Any]) -> bool`:
      1. If `not enabled`, return `True`.
      2. Extract ISO-8601 timestamp via `extract_frame_timestamp(frame)`.
      3. If `frame_ts` is present and `frame_ts < since_timestamp`, return `False` (drop historical replay frame).
      4. Otherwise return `True`.

---

### 2.4 Integration Layer (`protocols.py` + `stream.py` — Modules)

- **`protocols.py` (Single Module, ~30 SLOC):**
  - Defines PEP 544 `RawFrameStreamProtocol(Protocol)`:
    ```python
    class RawFrameStreamProtocol(Protocol):
        def open_stream(
            self, endpoint: str = "/api/v1/stream", topic: str | None = None
        ) -> AsyncIterator[Mapping[str, Any]]: ...
    ```
  - Enables offline constructor injection of in-memory fakes in `tests/unit/` (`UC-03`) without mocking `ed-transport` HTTP internals.
- **`stream.py` (Single Module, ~90–120 SLOC):**
  - Defines `StreamConfig` (frozen dataclass: `base_url`, `endpoint="/api/v1/stream"`, `topic=None`, `filter_historical=True`, `since_timestamp=None`, `api_key=None`).
  - Defines `HydratedStream` (async context manager + PEP 525 async iterator):
    - Accepts `config: StreamConfig` and optional `raw_stream: RawFrameStreamProtocol | None = None`.
    - Defaults to creating an `ed-transport` `TransportClient` when `raw_stream` is `None`.
    - Pipeline per frame: `raw_stream.open_stream()` $\to$ `HistoricalFrameFilter.should_accept()` $\to$ `hydrate_frame()` $\to$ `yield item` (`StatusTelemetry | JournalEvent`).
    - **Fault Isolation:** Malformed frames or unexpected hydration exceptions are logged via standard `logging.getLogger(__name__)` and skipped—never terminating the async stream loop.

---

## 3. Dependency Graph & Integration Flow

### 3.1 PEP 508 Runtime Dependencies (`pyproject.toml`)

```toml
dependencies = [
    "ed-models",
    "ed-transport",
]
```

- **Included:** `ed-models` (imported by `hydrator/`), `ed-transport` (imported by `stream.py`).
- **Strictly Excluded (`RISK-11`):** `ed-telemetry`, `ed-state-client`, `ed-event-client`, `ed-ui`, `ed-integration-smoke`.

### 3.2 Internal Acyclic DAG & Data Flow

```mermaid
flowchart TD
    subgraph ExternalLower ["Lower-Layer PEP 508 Dependencies"]
        Transport["ed-transport (Stage 1: SSE Wire)"]
        Models["ed-models (Data Schemas)"]
    end

    subgraph CorePkg ["src/ed_client_core/ (Strict Acyclic DAG)"]
        Facade["__init__.py (Top-Level Facade: 9 symbols)"]
        Stream["stream.py (HydratedStream, StreamConfig)"]
        Proto["protocols.py (RawFrameStreamProtocol)"]
        Filters["filters.py (HistoricalFrameFilter)"]
        Hydrator["hydrator/ (__init__.py, _status.py, _journal.py)"]
        Envelope["envelope.py (unwrap_envelope, extract_frame_timestamp)"]

        Facade --> Stream
        Facade --> Proto
        Facade --> Filters
        Facade --> Hydrator
        Facade --> Envelope

        Stream --> Proto
        Stream --> Filters
        Stream --> Hydrator
        Filters --> Envelope
        Hydrator --> Envelope
    end

    Stream --> Transport
    Hydrator --> Models
```

---

## 4. Top-Level Facade Access (`src/ed_client_core/__init__.py`)

The Top-Level Facade exposes **9 curated symbols** (well under the `MAX_FACADE_EXPORTS = 15` cap):

```python
"""Public Top-Level Facade for ed-client-core."""

from .envelope import unwrap_envelope as unwrap_envelope
from .filters import HistoricalFrameFilter as HistoricalFrameFilter
from .hydrator import hydrate_frame as hydrate_frame
from .hydrator import hydrate_journal_event as hydrate_journal_event
from .hydrator import hydrate_status as hydrate_status
from .protocols import RawFrameStreamProtocol as RawFrameStreamProtocol
from .stream import HydratedStream as HydratedStream
from .stream import StreamConfig as StreamConfig

__version__ = "0.1.0"

__all__ = [
    "HistoricalFrameFilter",
    "HydratedStream",
    "RawFrameStreamProtocol",
    "StreamConfig",
    "__version__",
    "hydrate_frame",
    "hydrate_journal_event",
    "hydrate_status",
    "unwrap_envelope",
]
```

### Downstream Consumption Ergonomics

- **Both `ed-state-client` and `ed-event-client` consume one identical 3-line pattern:**
  ```python
  from ed_client_core import HydratedStream, StreamConfig

  async with HydratedStream(StreamConfig(base_url="http://localhost:8080")) as stream:
      async for item in stream:  # StatusTelemetry | JournalEvent
          ...
  ```
- **Pure Primitive Usage (e.g., `ed-state-client` Initial State Seeding via `GET /api/v1/state`):**
  ```python
  from ed_client_core import hydrate_journal_event, hydrate_status
  ```

---

## 5. Domain & Process Invariants

1. **Zero State Retention & Zero Callback Fanout:** `ed-client-core` never stores RAM **Snapshots**, never runs **Reducers**, and never maintains an **Event Bus** or subscriber registry.
2. **Idempotent, Pure Leaf Transforms:** `unwrap_envelope`, `hydrate_status`, `hydrate_journal_event`, and `hydrate_frame` have zero side effects and zero network I/O; identical inputs always yield identical outputs.
3. **Never-Crash Malformed Frame Policy:** Corrupt JSON strings, missing keys, or unknown Frontier event types return `None` from leaf functions and are logged + skipped by `HydratedStream`.
4. **Pull-Paced Backpressure (PEP 525):** `HydratedStream` yields one hydrated item at a time via `async for`, letting `ed-state-client` and `ed-event-client` control consumption pacing.

---

## 6. Compatibility Matrix with ADR-0001 Governance Suite

| ADR-0001 Automated Test | Design Compatibility Verification |
| :--- | :--- |
| `test_facade.py` (zero-logic AST, silent import, sorted `__all__`, `as` re-exports, <= 15 cap) | **Compatible.** Root `__init__.py` exports 9 sorted symbols with `as` syntax and zero logic. `hydrator/__init__.py` declares sorted `__all__` and explicit `as` re-exports (note: `hydrate_frame` router function lives in `hydrator/_router.py` and is re-exported in `hydrator/__init__.py` so subpackage `__init__.py` also stays zero-logic). |
| `test_topology.py` (single `src/` root, `py.typed`, `_`-prefixed internals, 400/200 SLOC caps, banned names, Shared-Symbol Exception) | **Compatible.** All modules < 150 SLOC; `hydrator/` internal files (`_status.py`, `_journal.py`, `_router.py`) are `_`-prefixed and < 120 SLOC; zero banned junk-drawer/DDD names; no `_errors.py`/`_types.py` created unless >= 2 siblings share it. |
| `test_import_graph.py` (strict DAG, pure leaf isolation from `stream` & network libs) | **Compatible.** Internal edges flow strictly downward (`stream` $\to$ `filters`/`hydrator`/`protocols` $\to$ `envelope`); `envelope`, `filters`, and `hydrator` never import `stream` or `ed_transport`/`httpx`/`socket`. |
| `test_dependencies.py` (PEP 508 direct deps, zero forbidden/upward packages) | **Compatible.** Only `ed-models` and `ed-transport` added to `pyproject.toml` `[project].dependencies`; zero forbidden packages. |
| `tests/unit/conftest.py` (offline socket-blocking guard, `UC-03`) | **Compatible.** `HydratedStream` accepts `RawFrameStreamProtocol` fakes via constructor injection so all unit tests execute 100% offline. |

---

## 7. Trade-Offs Considered

| Option | Pros | Cons | Verdict |
| :--- | :--- | :--- | :--- |
| **Option A: `hydrator/` as Subpackage (`_status.py`, `_journal.py`, `_router.py`) + Flat Modules for `envelope`, `filters`, `protocols`, `stream`** *(Proposed)* | Cleanly separates distinct Status bitmask vs. Journal event parsing; keeps every file < 120 SLOC; satisfies RFC-0001 Promotion Trigger #2 from day one. | Adds 1 subpackage directory up front. | **Recommended** |
| **Option B: Single Flat `hydrator.py` Module** | Fewer files initially (~200 SLOC). | Mixes bitmask arithmetic and journal schema dispatch in one file; likely requires promotion soon after adding companion snapshot hydration. | Viable alternative, lower cohesion |

---

## 8. Lifecycle & Next Steps

1. **Review RFC-0002** on branch `docs/rfc-0002-ingestion-pipeline-design`.
2. **Draft Business-Logic Risks & Use-Cases** on this same docs branch (e.g., `RISK-12+` for envelope drift / malformed frames, `UC-05+` for hydrated stream consumption).
3. **Freeze ADR-0002** and author **SDD-0001** (IEEE 1016) specifying exact signatures and phased PR milestones before writing `src/` code.
