---
title: "Master Risk Register: ed-client-core"
tags: ["architecture", "risk", "boehm", "inception", "ed-client-core"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Master Risk Register: `ed-client-core`

Governed by Barry Boehm's Software Risk Taxonomy ($RE = P \times I$, where Probability $P \in [1, 5]$ and Impact $I \in [1, 5]$).

- **Critical ($RE \ge 16$):** Architectural blocker; requires mitigation spike prior to construction.
- **Moderate ($9 \le RE \le 15$):** Actively monitored; mitigation planned in Elaboration.
- **Low ($RE < 9$):** Managed via standard engineering checks.

---

## Active Risk Ledger

| Risk ID | Risk Description | $P$ | $I$ | $RE$ | Priority | Status | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **RISK-01** | **Envelope Schema Drift:** `ed-telemetry` changes its SSE wrapper keys (`"payload"`, `"payload_json"`, `"raw_payload"`), breaking both `ed-state-client` and `ed-event-client`. | 3 | 4 | **12** | Moderate | `active` | Isolate all unwrapping inside `envelope.py` with contract fixture tests pinned to `ed-telemetry` wire examples. |
| **RISK-02** | **Scope Creep into State or Event Bus:** Stateful caches, **Reducers**, or **Event Bus** callbacks creep into `ed-client-core`, recreating the monolith. | 3 | 4 | **12** | Moderate | `active` | Enforce zero-state invariant in RFC-0001 / ADR-0001 and review PRs against strict single-responsibility boundaries. |
| **RISK-03** | **Malformed Frame Stream Crash:** An unexpected or corrupted Frontier JSON frame raises an unhandled exception inside `hydrator.py`, terminating the long-lived SSE stream. | 3 | 4 | **12** | Moderate | `active` | Catch and log deserialization errors per frame inside `stream.py` without breaking the `AsyncIterator` loop. |
| **RISK-04** | **Transitive Dependency Leakage:** Downstream clients silently rely on `ed-transport` or `ed-models` via `ed-client-core` without declaring direct dependencies (violating PEP 508 best practices). | 2 | 3 | **6** | Low | `active` | Document Direct Dependency Rule in RFC-0001 and enforce explicit `pyproject.toml` declarations in downstream repos. |
| **RISK-05** | **Missing `py.typed` Marker (PEP 561):** Downstream strict MyPy checks fail or degrade to `Any` when importing `ed-client-core`. | 2 | 3 | **6** | Low | `active` | Include `src/ed_client_core/py.typed` from initial construction PR and verify with `mypy --strict`. |
| **RISK-06** | **Facade Bypass / Private Module Coupling:** Downstream packages directly import `_`-prefixed internal modules instead of the Top-Level Facade (`__init__.py`), causing silent breakage during internal refactors. | 3 | 4 | **12** | Moderate | `active` | Enforce explicit `__all__` exports in `__init__.py`, document public API contracts, and lint against private cross-package imports. |
| **RISK-07** | **Sibling Circular Imports:** Flat sibling modules (`a.py` $\leftrightarrow$ `b.py`) or subpackage internals (`_a.py` $\leftrightarrow$ `_b.py`) import each other directly, causing runtime `ImportError`. | 3 | 3 | **9** | Moderate | `active` | Extract shared types/exceptions into `_types.py` or `_errors.py` only when $\ge 2$ siblings share them; keep leaf modules acyclic. |
| **RISK-08** | **Uncontrolled Module Bloat (Missed Subpackage Promotion):** A flat `.py` module grows past 300–400 lines without being promoted to a subpackage, increasing cognitive load and merge conflicts. | 3 | 3 | **9** | Moderate | `active` | Enforce the RFC-0001 Section 2.3 promotion gate during PR review whenever a module crosses 300–400 lines or acquires divergent mechanics. |
| **RISK-09** | **Package-by-Layer / Junk-Drawer Regression:** Contributors introduce `_helpers.py`, `_utils.py`, or `_classes.py` inside flat modules or subpackages, eroding functional cohesion. | 3 | 2 | **6** | Low | `active` | Enforce Package-by-Feature naming in PR reviews; reject generic structural layer filenames unless justified by the shared-symbol exception. |
| **RISK-10** | **Breaking Public Imports During Module $\to$ Subpackage Promotion:** Converting `module.py` into `module/` omits a previously public symbol from `module/__init__.py`, breaking downstream callers. | 2 | 4 | **8** | Low | `active` | Require a regression import test asserting every symbol in `__all__` remains importable from both `ed_client_core` and `ed_client_core.<subpackage>`. |
| **RISK-11** | **Upward Dependency / Layer Inversion:** Core package accidentally imports from higher-level consuming packages or remote server daemons, creating cyclic dependency graphs. | 1 | 5 | **5** | Low | `active` | Restrict `pyproject.toml` strictly to lower-layer direct dependencies (PEP 508) and verify dependency direction in CI. |
