---
title: "RFC-0001: Flat Modular Library Architecture and Core Ingestion Package Best Practices"
rfc_id: "RFC-0001"
status: "draft"
authors: ["@mnaatjes"]
tags: ["architecture", "rfc", "core-ingestion-package", "flat-modular", "facade", "pep", "python"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# RFC-0001: Flat Modular Library Architecture and Core Ingestion Package Best Practices

## 1. Summary & Context

When decoupling `ed-fleet-client` into two single-paradigm client packages—`ed-state-client` (**Scoreboard / Pull**) and `ed-event-client` (**Doorbell / Push**)—three wire-to-domain ingestion stages are 100% duplicated across both clients:

1. **Envelope Unwrapping:** Extracting nested JSON strings (`"payload"`, `"payload_json"`, or `"raw_payload"`) from `ed-telemetry` SSE/topic transport wrappers.
2. **Domain Hydration:** Translating raw JSON dictionaries and 64-bit cockpit status bitmasks (`Flags`, `Flags2`) into strongly-typed `ed-models` dataclasses (`StatusTelemetry`, `JournalEvent`).
3. **Historical Frame Filtering:** Dropping frames where `timestamp < session_start` so stream reconnects do not replay past events.

This RFC establishes the architectural blueprint, best practices, dependency rules, and governing Python Enhancement Proposals (PEPs) for housing these three stages inside a dedicated **Core Ingestion Package (CIP)** named `ed-client-core`.

---

## 2. Best Practices: Flat Modular Library with a Top-Level Facade

A **Flat Modular Library with a Top-Level Facade** organizes a focused Python package as shallow, single-responsibility modules beneath **one** package namespace, exposing a clean public API at `__init__.py`.

### 2.1 Canonical Directory Topology

```text
ed-client-core/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── architecture/
├── src/
│   └── ed_client_core/
│       ├── __init__.py       # Top-Level Facade: curated public API (__all__)
│       ├── py.typed          # PEP 561 marker for downstream type checkers
│       ├── envelope.py       # Pure functions: unwrap transport Envelopes
│       ├── hydrator.py       # Pure functions: dict/bitmask -> ed-models
│       ├── filters.py        # Pure logic: Historical Frame Filtering
│       ├── protocols.py      # PEP 544 Protocol interfaces for test injection
│       └── stream.py         # Orchestrator: composes ed-transport + pipeline
└── tests/
    ├── test_envelope.py
    ├── test_hydrator.py
    ├── test_filters.py
    └── test_stream.py
```

### 2.2 Core Structural Principles

1. **Single Namespace Package (`src/ed_client_core/`):** Never place multiple top-level folders directly under `src/` (e.g., `src/envelope/`, `src/filters/`). Multiple top-level roots pollute Python's global import namespace and cause collisions with third-party packages.
2. **Top-Level Facade (`__init__.py` + `__all__`):** Re-export the primary user-facing symbols (`HydratedStream`, `StreamConfig`, `unwrap_envelope`, `hydrate_frame`) in `ed_client_core/__init__.py` and declare `__all__` explicitly. Consuming libraries never have to memorize deep internal paths.
3. **Pure Leaf Modules:** Keep `envelope.py`, `hydrator.py`, and `filters.py` completely free of network I/O and global mutable state. Pure functions accept plain inputs and return typed outputs, making unit testing instantaneous without mocking HTTP servers.
4. **Protocol Seams Instead of Heavy Containers:** Define minimal `typing.Protocol` interfaces in `protocols.py` (for example, `RawFrameStreamProtocol`) so `stream.py` accepts either a real `ed-transport` `TransportClient` or an in-memory fake async iterator in unit tests—without needing a multi-file DI container or driving/driven adapter tree.
5. **Dual-Tier Developer UX:**
   - **Primary UX (90% of callers):** One flat import (`from ed_client_core import HydratedStream, StreamConfig`).
   - **Advanced / Test UX:** Direct submodule import of pure primitives (`from ed_client_core.hydrator import hydrate_frame`).

### 2.3 Module-to-Subpackage Promotion & Package-by-Feature Rules

#### Canonical Python Terminology

- **Package:** A directory containing `__init__.py` (`src/ed_client_core/`).
- **Module (or Submodule):** A single `.py` file inside a package (`envelope.py`, `hydrator.py`, `filters.py`).
- **Subpackage:** A directory containing `__init__.py` nested inside a parent package (`src/ed_client_core/hydrator/`).

#### Promotion Invariants (When a Module Becomes a Subpackage)

Every component under `src/ed_client_core/` starts as a single `.py` **Module**. Promote a **Module** to a **Subpackage** if and only if **at least one** of the following conditions holds:

1. **Size Threshold:** The module exceeds **~300–400 lines** of production code, degrading single-glance readability.
2. **Divergent Input/Parsing Mechanics:** The module handles two or more structurally distinct data formats (for example, `Status.json` 64-bit bitmasks vs. 285+ named Frontier Journal event schemas).
3. **Independent Reasons to Change:** Changes to one sub-responsibility repeatedly touch unrelated logic in the same file, increasing regression risk.

**Non-Breaking Promotion Invariant:** Promoting `hydrator.py` to `hydrator/` **must never break downstream imports**. The new `hydrator/__init__.py` must re-export every public symbol previously defined in `hydrator.py` and declare `__all__`, preserving both `from ed_client_core import hydrate_frame` and `from ed_client_core.hydrator import hydrate_frame`.

#### Package-by-Feature vs. Package-by-Layer Invariants

Inside any promoted subpackage, organize private files strictly by **Package-by-Feature (Functional Cohesion)** rather than **Package-by-Layer (Technical Structure)**:

| Rule | Enforcement Invariant |
| :--- | :--- |
| **Private Prefix (`_`)** | All internal implementation modules inside a subpackage must use a leading underscore (`_status.py`, `_journal.py`). Only `__init__.py` is public. |
| **Functional Cohesion** | Group code by **what data shape or capability it owns** (`_status.py`, `_journal.py`) so fixing a bug requires opening one file (Locality of Change). |
| **No Junk-Drawer / Layer Files** | Do **not** create structural layer files (`_classes.py`, `_controllers.py`, `_helpers.py`, `_utils.py`) or DDD/Hexagonal layers (`entities/`, `repositories/`, `ports/`) inside a CIP subpackage. |
| **Shared-Symbol Exception** | Create a structural file (`_errors.py` or `_types.py`) **only** when **2 or more** sibling files inside the subpackage require the exact same exception or type, preventing circular imports. |
| **Bounded File Size** | Keep each private `_`-prefixed module focused (~50–150 lines) with isolated unit tests. |

#### Subpackage Directory Topology Example (`hydrator/` Promoted)

```text
src/ed_client_core/
├── __init__.py             # Top-Level Package Facade (public API)
├── py.typed                # PEP 561 typing marker
├── envelope.py             # Remains a single Module (< 300 lines)
├── filters.py              # Remains a single Module (< 300 lines)
├── protocols.py            # PEP 544 Protocol seams for testing
├── stream.py               # Composes ed-transport + pipeline
└── hydrator/               # Promoted Subpackage (Package-by-Feature)
    ├── __init__.py         # Subpackage Facade: re-exports hydrate_frame (__all__)
    ├── _status.py          # Private: Status.json & 64-bit bitmask hydration
    ├── _journal.py         # Private: Frontier Journal event hydration
    └── _errors.py          # Private (Exception Rule): HydrationError shared by _status & _journal
```

### 2.4 Top-Level Facade (`__init__.py`) Rules & Invariants

Independent of business logic, `src/ed_client_core/__init__.py` acts as the package's curated public boundary and must obey **5 strict architectural invariants**:

| Invariant | Rule | Rationale |
| :--- | :--- | :--- |
| **1. Zero Logic & Zero Import-Time Side Effects** | `__init__.py` contains **no implementation logic**—only re-exports, `__all__`, and optional `__version__`. Importing the package must never open sockets, read environment variables, configure root loggers, or mutate global state. | Guarantees fast, deterministic `import` in tests, CLIs, and type checkers (`RISK-07`). |
| **2. Explicit `__all__` & Explicit Re-Exports** | Ban wildcard imports (`from .mod import *`). Declare a sorted `__all__` list and use explicit re-export syntax (`from .stream import HydratedStream as HydratedStream`). | Satisfies `mypy --strict` (`--no-implicit-reexport`) and prevents accidental leakage of internal helpers (`RISK-04`). |
| **3. Curated Minimal Surface Area** | Export only primary entrypoints, configuration dataclasses, public exceptions, and core protocols (~5–15 symbols). Keep internal helpers out of `__init__.py`. | Minimizes public API surface so internal modules can be refactored freely without breaking callers (`RISK-05`). |
| **4. SemVer Stability Contract** | Every symbol listed in `__all__` is a binding Semantic Versioning promise. Renaming or removing any symbol in `__all__` requires a `DeprecationWarning` cycle or a **MAJOR** version bump. | Protects downstream packages (`ed-state-client`, `ed-event-client`) from surprise breaking upgrades. |
| **5. Fast Startup (PEP 562 Lazy Loading)** | Keep top-level imports lightweight. If an optional heavy dependency is ever introduced, load it lazily via module-level `__getattr__` (PEP 562) rather than eagerly at import time. | Keeps baseline package import latency minimal for all consumers. |

#### Canonical `__init__.py` Pattern

```python
"""Public Top-Level Facade for ed-client-core."""

from .envelope import unwrap_envelope as unwrap_envelope
from .filters import HistoricalFrameFilter as HistoricalFrameFilter
from .hydrator import hydrate_frame as hydrate_frame
from .stream import HydratedStream as HydratedStream
from .stream import StreamConfig as StreamConfig

__all__ = [
    "HistoricalFrameFilter",
    "HydratedStream",
    "StreamConfig",
    "hydrate_frame",
    "unwrap_envelope",
]
```

---

## 3. Best Practices: Core Ingestion Package (CIP) Architecture

Major cloud SDK families (AWS `botocore`, Google `google-api-core`, Azure `azure-core`) follow strict invariants for shared core ingestion layers sitting directly underneath specialized client SDKs:

### 3.1 Dependency Boundary Rules

| Package | Direct Dependency of `ed-client-core`? | Rationale |
| :--- | :--- | :--- |
| **`ed-transport`** | **Yes** | Directly imported by `stream.py` to open resilient SSE streams and execute `GET` requests. |
| **`ed-models`** | **Yes** | Directly imported by `hydrator.py` to construct `StatusTelemetry` and `JournalEvent` dataclasses. |
| **`ed-telemetry`** | **No (Strictly Forbidden)** | `ed-telemetry` is a separate network daemon (**The Game**). Clients communicate with it over HTTP/SSE, never via Python `import`. |
| **`ed-state-client` / `ed-event-client`** | **No (Strictly Forbidden)** | Upper-layer clients depend downward on `ed-client-core`. Lower layers must never know upper layers exist (acyclic DAG). |
| **`ed-ui` / `ed-integration-smoke`** | **No (Strictly Forbidden)** | UI applications and integration test harnesses must never leak into core ingestion libraries. |

### 3.2 Operational & Runtime Invariants

1. **Zero Business State & Zero Callback Dispatch:** `ed-client-core` holds no RAM **Snapshots**, runs no **Reducers**, and maintains no **Event Bus**. Its sole output is a typed asynchronous stream (`AsyncIterator[StatusTelemetry | JournalEvent]`).
2. **Pull-Paced Backpressure (`async for`):** Exposing the hydrated stream as an `AsyncIterator` lets each consuming package (`ed-state-client` or `ed-event-client`) pull the next hydrated item only when ready, preventing unbounded memory growth.
3. **Fault Isolation on Malformed Frames:** A single unparseable JSON frame or unknown Frontier event schema must be logged and skipped (or yielded via an explicit diagnostic hook)—never crash the long-lived SSE ingestion loop.
4. **Explicit Direct Dependencies in Consumers:** Consuming packages (`ed-state-client`, `ed-event-client`) declare `ed-client-core` in their `pyproject.toml`, and also explicitly declare `ed-models` if they import `ed_models` types directly. They do **not** need to declare `ed-transport` unless they import it directly.

---

## 4. Objective Trade-Off Matrix

| Decision Driver | Option A: Flat Modular + Top-Level Facade *(Proposed)* | Option B: Full Hexagonal Template (`core/ports/adapters/bootstrap`) | Option C: Multi-Top-Level `src/{a,b,c}/` |
| :--- | :--- | :--- | :--- |
| **Cognitive Load & Readability** | **High** — 6 flat files, 1-level imports, immediate clarity. | **Low** — 4 nested layers and DI boilerplate for ~200 lines of plumbing. | **Medium** — Shallow files, but unclear package ownership. |
| **Import UX for Downstream Clients** | **Best** — `from ed_client_core import HydratedStream`. | **Verbose** — Deep paths or mandatory container factory calls. | **Fragile** — Global namespace collisions (`import filters`). |
| **Unit Testability** | **High** — Pure leaf functions + PEP 544 `Protocol` injection. | **High** — Explicit ABC ports and mock adapters. | **High** — Pure functions, but awkward packaging metadata. |
| **Appropriateness for CIP Scope** | **Ideal** — Proportional to stateless ingestion plumbing. | **Over-engineered** — Best reserved for stateful domains (`ed-state-client`). | **Anti-pattern** — Violates Python packaging conventions. |

---

## 5. Relevant Python Enhancement Proposals (PEPs)

The following PEPs directly govern the packaging, typing, dependency declarations, and runtime contracts of `ed-client-core`:

| PEP | Title | Direct Application to `ed-client-core` |
| :--- | :--- | :--- |
| **PEP 508** | *Dependency Specification for Python Software Packages* | Governs exact dependency strings in `pyproject.toml` (`dependencies = ["ed-models", "ed-transport"]`) and environment markers. Enforces the Direct Dependency Rule. |
| **PEP 517 & PEP 518** | *Build-System Independent Builds & `pyproject.toml`* | Standardizes isolated builds (`hatchling`) and build-time dependency declaration inside `pyproject.toml` without legacy `setup.py`. |
| **PEP 621** | *Storing Project Metadata in `pyproject.toml`* | Standardizes `[project]` metadata (`name`, `version`, `requires-python`, `dependencies`) across all `ed-*` repositories. |
| **PEP 544** | *Protocols: Structural Subtyping (Static Duck Typing)* | Enables lightweight dependency injection in `protocols.py` (`class RawFrameStream(Protocol)`) so `stream.py` stays decoupled from concrete `ed-transport` internals during unit tests—without ABC inheritance boilerplate. |
| **PEP 561** | *Distributing and Packaging Type Information* | Requires an empty `src/ed_client_core/py.typed` marker file so downstream strict MyPy checks in `ed-state-client` and `ed-event-client` trust `ed-client-core`'s type annotations. |
| **PEP 562** | *Module `__getattr__` and `__dir__`* | Enables lazy loading of optional heavy dependencies or emitting `DeprecationWarning` on deprecated Top-Level Facade symbols without slowing down baseline `import ed_client_core`. |
| **PEP 525** | *Asynchronous Generators* | Governs `async def open_stream(...) -> AsyncIterator[...]: yield ...`, providing native `async for` consumption and natural backpressure. |
| **PEP 420** | *Implicit Namespace Packages* | Explains why `ed-client-core` intentionally uses a **regular package** (with `__init__.py` as the Top-Level Facade) rather than an implicit namespace package, ensuring explicit public API exports via `__all__`. |
| **PEP 8** | *Style Guide for Python Code (`__all__` & Imports)* | Governs explicit `__all__` declaration in `__init__.py`, snake_case module naming, and clean top-level public vs. `_private` naming boundaries. |

---

## 6. Lifecycle & Next Steps

1. **Review:** Confirm consensus on Option A (Flat Modular + Top-Level Facade) and the dependency/PEP invariants above.
2. **Elaboration — Freeze ADR:** Promote the accepted decision into immutable MADR 3.0 record `architecture/adr/0001_flat_modular_core_ingestion_architecture.md`.
3. **Elaboration — Draft SDD:** Author IEEE 1016 design spec `architecture/designs/0001_core_ingestion_pipeline_sdd.md` specifying exact function signatures, error handling, and phased PR milestones before writing `src/`.
