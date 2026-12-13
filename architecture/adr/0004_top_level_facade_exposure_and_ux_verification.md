---
title: "ADR-0004: Top-Level Facade Exposure, Downstream UX Ergonomics, and Facade Verification"
adr_id: "ADR-0004"
status: "accepted"
authors: ["@mnaatjes"]
tags: ["architecture", "adr", "madr", "facade", "ux", "public-api", "semver", "ed-client-core"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
related_rfcs:
  - "architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md"
  - "architecture/rfcs/0002_core_ingestion_pipeline_processes.md"
related_use_cases:
  - "architecture/use-cases/UC-01_import_public_facade_api.md"
  - "architecture/use-cases/UC-04_evolve_or_deprecate_facade_symbol.md"
  - "architecture/use-cases/UC-05_consume_hydrated_telemetry_stream.md"
  - "architecture/use-cases/UC-06_hydrate_single_telemetry_snapshot_payload.md"
supersedes: []
---

# ADR-0004: Top-Level Facade Exposure, Downstream UX Ergonomics, and Facade Verification

## 1. Context and Problem Statement

After Process 1 (`ADR-0002`) establishes module-dependent governance and Process 2 (`ADR-0003`) implements and unit-tests `envelope.py`, `hydrator/`, `filters.py`, `protocols.py`, and `stream.py`, those capabilities must be surfaced cleanly through `src/ed_client_core/__init__.py` (the **Top-Level Facade**).

Downstream maintainers building `ed-state-client` (**Scoreboard / Pull**) and `ed-event-client` (**Doorbell / Push**) must be able to consume `ed-client-core` through a single, predictable, minimal import surface without ever reaching into private `_`-prefixed internals (`RISK-01`), triggering import-time side effects (`RISK-07`), or suffering SemVer lock-in from bloated exports (`RISK-05`).

---

## 2. Decision Drivers

1. **One-Import Primary UX (`UC-01`, `UC-05`, `UC-06`):** Both `ed-state-client` and `ed-event-client` must be able to import everything they need directly from `ed_client_core`.
2. **Strict Facade Hygiene (`ADR-0001`, `UC-04`):** Zero executable logic in `__init__.py`, explicit `as` re-exports, sorted `__all__`, <= 15 curated symbols, and `mypy --strict` (`--no-implicit-reexport`) compliance.
3. **Verified Consumer Ergonomics:** Automated facade UX tests must prove that real downstream call patterns (streaming + single-payload REST seeding + offline fake injection) work cleanly using only Top-Level Facade imports.

---

## 3. Considered Options

1. **Option 1: Curated 9-Symbol Top-Level Facade + Dedicated Facade UX & Contract Test Suite** *(Recommended)*
   - Re-export exactly 9 public symbols in `src/ed_client_core/__init__.py` (4 primary stream/config/filter/protocol types + 4 pure functions + `__version__`) and verify both consumer ergonomics and architecture invariants automatically.
2. **Option 2: Stream-Only Facade (`HydratedStream` + `StreamConfig` Only)**
   - Forces `ed-state-client` to reach into internal submodules when hydrating REST snapshot seeds (`GET /api/v1/state`, `UC-06`), degrading UX.
3. **Option 3: Re-Export All Internal Helpers & Submodule Symbols**
   - Violates the curated surface invariant (`RISK-05`), risks breaching the 15-symbol cap, and locks internal helpers into SemVer public API commitments.

---

## 4. Decision Outcome

**Chosen Option:** **Option 1 — Curated 9-Symbol Top-Level Facade + Dedicated Facade UX & Contract Test Suite.**

### 4.1 Exact Curated Public Surface (`src/ed_client_core/__init__.py`)

| Exported Symbol | Origin | Primary Downstream Caller (`ed-state-client` / `ed-event-client`) |
| :--- | :--- | :--- |
| `HistoricalFrameFilter` | `envelope` $\leftarrow$ `filters.py` | Direct replay filtering or custom stream pipelines (`UC-07`). |
| `HydratedStream` | `stream.py` | Primary async iterator for both `ed-state-client` and `ed-event-client` (`UC-05`). |
| `RawFrameStreamProtocol` | `protocols.py` | Typing custom transports and offline unit-test fakes (`UC-03`). |
| `StreamConfig` | `stream.py` | Immutable configuration passed to `HydratedStream` (`UC-05`). |
| `__version__` | `__init__.py` | Package version introspection. |
| `hydrate_frame` | `hydrator/` | Unified single-frame hydration (`UC-06`). |
| `hydrate_journal_event` | `hydrator/` | Direct journal event hydration during REST seeding (`UC-06`). |
| `hydrate_status` | `hydrator/` | Direct `Status.json` hydration during REST seeding (`UC-06`). |
| `unwrap_envelope` | `envelope.py` | Direct transport envelope unwrapping (`UC-06`). |

**Total Public Symbols:** `9` (well below `MAX_FACADE_EXPORTS = 15`). Internal helper `extract_frame_timestamp` and all `hydrator/_*.py` modules remain non-facade implementation details unless explicitly promoted via `UC-04`.

### 4.2 Verified Downstream UX Recipes

1. **Streaming Consumer (`ed-state-client` & `ed-event-client`):**
   ```python
   from ed_client_core import HydratedStream, StreamConfig

   async with HydratedStream(StreamConfig(base_url="http://localhost:8080")) as stream:
       async for item in stream:
           ...
   ```
2. **REST Snapshot Seeding (`ed-state-client`):**
   ```python
   from ed_client_core import hydrate_journal_event, hydrate_status
   ```
3. **Offline Unit-Testing (`UC-03`):**
   ```python
   from ed_client_core import HydratedStream, RawFrameStreamProtocol, StreamConfig
   ```

### 4.3 Required Facade Tests (`tests/unit/test_public_facade_ux.py` + `tests/architecture/test_facade.py`)

1. **Exact Public Surface Regression Test:** Assert `set(ed_client_core.__all__)` equals the exact 9 documented symbols and every symbol is importable directly from `ed_client_core` (`UC-01`, `RISK-06`).
2. **End-to-End Facade UX Test (Streaming):** Import *only* from `ed_client_core`, inject a `RawFrameStreamProtocol` fake, iterate via `async with HydratedStream(StreamConfig(...))`, and assert hydrated `StatusTelemetry` and `JournalEvent` objects are yielded.
3. **End-to-End Facade UX Test (Single-Payload Seeding):** Import *only* `unwrap_envelope`, `hydrate_status`, `hydrate_journal_event`, and `hydrate_frame` from `ed_client_core` and verify wrapped `Status.json` and Journal payloads hydrate cleanly.
4. **Architecture Gate Verification:** Existing `tests/architecture/test_facade.py` confirms zero logic AST in `__init__.py`, sorted `__all__`, explicit `as` re-exports, <= 15 exports, and silent subprocess import (`RISK-04`, `RISK-05`, `RISK-07`).

---

### 4.4 Consequences

#### Positive Consequences
- **Zero Friction for Downstream Repos:** Both `ed-state-client` and `ed-event-client` interact exclusively with `ed_client_core`'s Top-Level Facade.
- **Protected Internal Refactorability:** Keeping `hydrator/_status.py`, `hydrator/_journal.py`, `hydrator/_router.py`, and internal helpers out of `__all__` preserves full SemVer freedom.

#### Negative Consequences
- **Intentional Gate for New Exports:** Exposing any 10th symbol requires updating `__all__`, `test_public_facade_ux.py`, and `CHANGELOG.md` per `UC-04`.

---

## 5. Validation & Touchpoints (Process 3 PR Scope)

1. `src/ed_client_core/__init__.py` — Wire all 9 explicit `as` re-exports and sorted `__all__`.
2. `tests/unit/test_public_facade_ux.py` — Verify exact `__all__` contract, streaming UX recipe, and single-payload seeding UX recipe using Top-Level Facade imports exclusively.
3. `README.md` & `CHANGELOG.md` — Update usage quickstart with the verified Top-Level Facade recipes.
4. Full gate verification via `.venv/bin/python scripts/verify.py` and `uv build --wheel`.
