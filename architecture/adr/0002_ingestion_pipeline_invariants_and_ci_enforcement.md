---
title: "ADR-0002: Ingestion Pipeline Invariants, Subpackage Governance, and CI Enforcement Extensions"
adr_id: "ADR-0002"
status: "accepted"
authors: ["@mnaatjes"]
tags: ["architecture", "adr", "madr", "ci-cd", "governance", "invariants", "ingestion", "ed-client-core"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
related_rfcs:
  - "architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md"
  - "architecture/rfcs/0002_core_ingestion_pipeline_processes.md"
related_use_cases:
  - "architecture/use-cases/UC-02_promote_module_to_subpackage.md"
  - "architecture/use-cases/UC-05_consume_hydrated_telemetry_stream.md"
supersedes: []
---

# ADR-0002: Ingestion Pipeline Invariants, Subpackage Governance, and CI Enforcement Extensions

## 1. Context and Problem Statement

`ADR-0001` established the baseline non-business-logic governance suite (`pyproject.toml`, `scripts/verify.py`, `tests/architecture/`, and `.github/workflows/ci.yml`) for an empty `ed-client-core` package root.

Adding the Stages 3–5 ingestion Modules and Subpackages specified in `RFC-0002` (`envelope.py`, `hydrator/`, `filters.py`, `protocols.py`, `stream.py`) introduces module-dependent invariants and risks (`RISK-12`–`RISK-17`) that the baseline suite does not yet check:

- Direct PEP 508 dependencies (`ed-models`, `ed-transport`) must be pinned in `pyproject.toml` (`[tool.uv.sources]`) and validated without breaking `mypy --strict`.
- The internal DAG has a strict module hierarchy (`stream` $\to$ `filters`/`hydrator`/`protocols` $\to$ `envelope`) where `envelope` must have zero sibling imports and `hydrator` must never import `filters`, `protocols`, or `stream`.
- Promoted subpackage facades (`hydrator/__init__.py`) must satisfy the same zero-logic AST invariant as the root `__init__.py`.
- Zero state stores, reducers, deduplication caches, or event-bus registries may creep into `ed-client-core` (`RISK-16`).
- CI wheel verification must confirm the promoted `hydrator/` subpackage and all new modules are packaged inside the built `.whl`.

---

## 2. Decision Drivers

1. **Prevent Architectural Regression Before Code Lands (Process 1 First):** Extend `tests/architecture/` and CI *before* writing ingestion business logic so every new module is governed from its first commit.
2. **Strict Dependency Pinning (`RISK-17`):** Pin `ed-models` and `ed-transport` deterministically via `uv.lock` while keeping `ed-telemetry` and all higher-level clients forbidden.
3. **Zero Monolith Creep (`RISK-16`):** Mechanically guard against state-store, reducer, or pub/sub symbols entering `ed-client-core`.

---

## 3. Considered Options

1. **Option 1: Extend ADR-0001 Governance Suite Incrementally for Ingestion Modules/Subpackages** *(Recommended)*
   - Add targeted AST, DAG, subpackage-facade, and wheel-manifest assertions directly into the existing `tests/architecture/` files and `.github/workflows/ci.yml`, plus pin `ed-models` and `ed-transport` in `pyproject.toml`.
2. **Option 2: Rely Only on Baseline ADR-0001 Tests Without Module-Specific Rules**
   - Leaves internal DAG layering (`hydrator` $\not\to$ `filters`, `envelope` $\not\to$ siblings), subpackage `__init__.py` zero-logic AST, and zero-state/zero-bus naming guards unenforced.

---

## 4. Decision Outcome

**Chosen Option:** **Option 1 — Extend ADR-0001 Governance Suite Incrementally for Ingestion Modules/Subpackages.**

### 4.1 New Module-Dependent Invariants & Enforcement Mechanisms

| Target Area | New Invariant | Enforcement File | Exact Automated Mechanism |
| :--- | :--- | :--- | :--- |
| **PEP 508 Dependencies (`RISK-17`)** | `ed-models` and `ed-transport` declared as direct runtime dependencies and pinned via `[tool.uv.sources]` + `uv.lock`. | `pyproject.toml` + `tests/architecture/test_dependencies.py` | Add `dependencies = ["ed-models", "ed-transport"]` and pinned `[tool.uv.sources]`; add `[[tool.mypy.overrides]]` only if an upstream package lacks `py.typed`. Existing `test_dependencies.py` verifies all third-party imports match. |
| **Strict Internal Layer DAG (`RISK-02`)** | `envelope.py` imports **zero** sibling `ed_client_core` modules; `hydrator/` and `filters.py` may import **only** `envelope`; `protocols.py` imports **zero** sibling modules; only `stream.py` imports `ed_transport`. | `tests/architecture/test_import_graph.py` | Add an explicit `ALLOWED_INTERNAL_IMPORTS` adjacency allowlist test asserting every internal import edge in `src/ed_client_core/` conforms to the RFC-0002 Section 3.2 DAG. |
| **Subpackage Facade Zero-Logic Parity (`UC-02`)** | Promoted subpackages (e.g., `hydrator/__init__.py`) must obey the exact same zero-logic AST rule as root `__init__.py` (re-exports and sorted `__all__` only; routing logic lives in `hydrator/_router.py`). | `tests/architecture/test_facade.py` | Generalize `test_root_facade_contains_zero_logic_and_pep562_parity` to iterate over **all** `_iter_facade_files()` (`src/ed_client_core/**/__init__.py`). |
| **Zero-State / Zero-Event-Bus Guard (`RISK-16`)** | No module, class, or function in `ed-client-core` may introduce state stores, reducers, deduplication caches, or event-bus dispatchers. | `tests/architecture/test_topology.py` | Extend banned stems/identifiers to reject `reducer`, `reducers`, `state_store`, `state_engine`, `dispatcher`, `event_bus`, `dedup`, `projection` in filenames and top-level public symbol names. |
| **Wheel Packaging Completeness (PEP 517/561)** | Built wheel must include `ed_client_core/py.typed`, all flat modules (`envelope.py`, `filters.py`, `protocols.py`, `stream.py`), and `hydrator/` subpackage files. | `.github/workflows/ci.yml` | Expand the CI `zipfile` wheel check to assert `ed_client_core/hydrator/__init__.py` and all expected module paths exist inside `dist/*.whl`. |

---

### 4.2 Consequences

#### Positive Consequences
- **Guaranteed Layer Discipline:** Any accidental coupling (e.g., `hydrator/_status.py` importing `stream.py` or `ed_transport`) fails immediately in `scripts/verify.py`.
- **Clean Subpackage Facades:** Forcing `hydrator/__init__.py` to remain zero-logic keeps routing logic testable in `hydrator/_router.py`.

#### Negative Consequences
- **Explicit Allowlist Maintenance:** Adding a new future module to `ed-client-core` requires adding one entry to `ALLOWED_INTERNAL_IMPORTS` in `test_import_graph.py`.

---

## 5. Validation & Touchpoints (Process 1 PR Scope)

1. `pyproject.toml` & `uv.lock` — Add `ed-models` and `ed-transport` direct dependencies and pinned `[tool.uv.sources]`.
2. `tests/architecture/test_import_graph.py` — Add strict internal DAG allowlist + `stream.py`-only `ed_transport` rule.
3. `tests/architecture/test_facade.py` — Extend zero-logic AST enforcement to all subpackage `__init__.py` files.
4. `tests/architecture/test_topology.py` — Add zero-state / zero-event-bus identifier guard (`RISK-16`).
5. `.github/workflows/ci.yml` — Verify `hydrator/` subpackage and all modules inside the built wheel.
