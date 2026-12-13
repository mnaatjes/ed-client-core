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
