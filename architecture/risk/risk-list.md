---
title: "Master Risk Register: Flat Modular Core Architecture"
tags: ["architecture", "risk", "boehm", "inception", "flat-modular", "facade"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Master Risk Register: Flat Modular Core Architecture

Governed by Barry Boehm's Software Risk Taxonomy ($RE = P \times I$, where Probability $P \in [1, 5]$ and Impact $I \in [1, 5]$).

> **Scope:** This Inception register tracks **strictly non-business-logic architectural risks** inherent to a Flat Modular Core Python package with a lightweight Top-Level Facade (`__init__.py`). Domain- and business-logic risks will be added separately during Elaboration.

- **Critical ($RE \ge 16$):** Architectural blocker; requires mitigation spike prior to construction.
- **Moderate ($9 \le RE \le 15$):** Actively monitored; mitigation planned in Elaboration.
- **Low ($RE < 9$):** Managed via standard engineering checks.

---

## Active Risk Ledger (Ranked by Risk Exposure)

| Risk ID | Risk Description | $P$ | $I$ | $RE$ | Priority | Status | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **RISK-01** | **Facade Bypass / Private Module Coupling:** Downstream packages directly import `_`-prefixed internal modules instead of the Top-Level Facade (`__init__.py`), causing silent breakage during internal refactors. | 3 | 4 | **12** | Moderate | `active` | Enforce explicit `__all__` exports in `__init__.py`, document public API contracts, and lint against private cross-package imports. |
| **RISK-02** | **Sibling Circular Imports:** Flat sibling modules (`a.py` $\leftrightarrow$ `b.py`) or subpackage internals (`_a.py` $\leftrightarrow$ `_b.py`) import each other directly, causing runtime `ImportError`. | 3 | 3 | **9** | Moderate | `active` | Extract shared types/exceptions into `_types.py` or `_errors.py` only when $\ge 2$ siblings share them; keep leaf modules acyclic. |
| **RISK-03** | **Uncontrolled Module Bloat (Missed Subpackage Promotion):** A flat `.py` module grows past 300–400 lines without being promoted to a subpackage, increasing cognitive load and merge conflicts. | 3 | 3 | **9** | Moderate | `active` | Enforce the RFC-0001 Section 2.3 promotion gate during PR review whenever a module crosses 300–400 lines or acquires divergent mechanics. |
| **RISK-04** | **Wildcard / Implicit Re-Export Leakage:** Using `from .mod import *` or omitting explicit `as` re-exports in `__init__.py` leaks internal helpers and breaks `mypy --strict` (`--no-implicit-reexport`). | 3 | 3 | **9** | Moderate | `active` | Ban wildcard imports via Ruff (`F403`/`F405`), mandate explicit `__all__` + `as` re-exports, and enforce `mypy --strict` in CI. |
| **RISK-05** | **Bloated Facade / SemVer Lock-In:** Exporting too many internal symbols in `__init__.py` turns internal helpers into SemVer-bound public API, forcing breaking MAJOR releases on routine refactors. | 3 | 3 | **9** | Moderate | `active` | Cap `__init__.py` to curated entrypoints, config types, and public exceptions (~5–15 symbols); require review for any new `__all__` addition. |
| **RISK-06** | **Breaking Public Imports During Module $\to$ Subpackage Promotion:** Converting `module.py` into `module/` omits a previously public symbol from `module/__init__.py`, breaking downstream callers. | 2 | 4 | **8** | Low | `active` | Require a regression import test asserting every symbol in `__all__` remains importable from both the top-level package and the promoted subpackage. |
| **RISK-07** | **Import-Time Side Effects in Top-Level Facade:** `__init__.py` executes I/O, configures root logging, reads environment variables, or mutates global state on `import`, causing slow startup or hidden test failures. | 2 | 4 | **8** | Low | `active` | Enforce zero logic in `__init__.py` (re-exports and `__all__` only) and verify clean side-effect-free import in unit tests. |
| **RISK-08** | **Transitive Dependency Leakage (PEP 508):** Downstream packages silently rely on lower-layer dependencies exposed through the core package without declaring direct dependencies in their own `pyproject.toml`. | 2 | 3 | **6** | Low | `active` | Document the Direct Dependency Rule in RFC-0001 and enforce explicit `pyproject.toml` declarations in consuming repositories. |
| **RISK-09** | **Missing `py.typed` Marker (PEP 561):** Omitting `py.typed` causes downstream strict static type checks (`mypy --strict`) to fail or silently degrade imported types to `Any`. | 2 | 3 | **6** | Low | `active` | Ship an empty `py.typed` marker inside the package root from the initial construction PR and verify with `mypy --strict`. |
| **RISK-10** | **Package-by-Layer / Junk-Drawer Regression:** Contributors introduce `_helpers.py`, `_utils.py`, or `_classes.py` inside flat modules or subpackages, eroding functional cohesion. | 3 | 2 | **6** | Low | `active` | Enforce Package-by-Feature naming in PR reviews; reject generic structural layer filenames unless justified by the shared-symbol exception. |
| **RISK-11** | **Upward Dependency / Layer Inversion:** The core package accidentally imports from higher-level consuming packages or external server daemons, creating cyclic dependency graphs. | 1 | 5 | **5** | Low | `active` | Restrict `pyproject.toml` strictly to lower-layer direct dependencies (PEP 508) and verify dependency direction in CI. |

---

## Ingestion Pipeline Risks (RFC-0002, Ranked by Risk Exposure)

| Risk ID | Risk Description | $P$ | $I$ | $RE$ | Priority | Status | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **RISK-12** | **Envelope Wrapper Schema Drift:** `ed-telemetry` changes or renames SSE wrapper keys (`"raw_payload"`, `"payload_json"`, `"payload"`), causing `unwrap_envelope()` to return `None` across both downstream clients. | 3 | 4 | **12** | Moderate | `active` | Isolate all unwrapping inside `envelope.py` with contract fixture tests covering all wrapper variants and plain dicts. |
| **RISK-13** | **Malformed Frame / Unknown Event Stream Crash:** Corrupt JSON strings, missing keys, or newly added Frontier journal events raise unhandled exceptions inside `hydrator/` or `stream.py`, terminating the long-lived SSE stream. | 3 | 4 | **12** | Moderate | `active` | Return `None` from pure leaf functions on parse errors and catch/log per-frame exceptions inside `HydratedStream` without exiting the `AsyncIterator` loop. |
| **RISK-16** | **Scope Creep into State Reduction or Event Bus Dispatch:** Stateful caches, Reducers, Deduplication windows, or Subscriber callbacks creep into `ed-client-core`, recreating the monolith. | 3 | 4 | **12** | Moderate | `active` | Enforce the RFC-0002 Section 5 zero-state/zero-callback invariant in PR review and keep `HydratedStream` strictly a stateless PEP 525 `AsyncIterator`. |
| **RISK-14** | **Clock Skew & ISO-8601 Timezone Drift in Historical Filtering:** Raw string comparison of mixed ISO-8601 formats (`"Z"` vs `"+00:00"`) or host-vs-daemon clock skew drops live frames or leaks replayed history. | 3 | 3 | **9** | Moderate | `active` | Parse and compare timestamps as timezone-aware UTC `datetime` objects inside `filters.py` (`datetime.fromisoformat(...)`), tested with mixed offsets. |
| **RISK-15** | **Status vs. Journal Routing Ambiguity:** Payloads containing both `"event": "Status"` and `"Flags"` could be misrouted to `parse_journal_event()` instead of `hydrate_status()`, losing cockpit telemetry. | 2 | 4 | **8** | Low | `active` | Explicitly route `"event" == "Status"` (or `"Flags"` without a non-Status `"event"`) to `_status.py` in `hydrator/_router.py`, backed by routing matrix unit tests. |
| **RISK-17** | **Upstream `ed-models` / `ed-transport` Contract Drift:** Upstream breaking changes to `StatusTelemetry`, `parse_journal_event`, or `TransportClient.open_stream` break hydration or stream ingestion. | 2 | 4 | **8** | Low | `active` | Pin compatible revisions in `pyproject.toml` (`uv.lock`), verify `RawFrameStreamProtocol` statically via `mypy --strict`, and run unit contract tests in CI. |
