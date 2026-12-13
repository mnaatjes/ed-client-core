---
title: "Use-Case Specification: UC-03 Unit-Test Core Orchestrator via PEP 544 Protocol Injection"
use_case_id: "UC-03"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Core Package Maintainer"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-03 Unit-Test Core Orchestrator via PEP 544 Protocol Injection

## 1. Brief Description

A core package maintainer writes deterministic, offline unit tests for the package's stream orchestrator by injecting a lightweight in-memory fake object that structurally satisfies a PEP 544 `Protocol` defined in `protocols.py`, avoiding live network sockets, HTTP mocks, or heavyweight DI containers.

---

## 2. Actors

- **Primary Actor:** Core Package Maintainer.
- **Supporting Actors:** Test Runner (`pytest`), Static Type Checker (`mypy --strict`).

---

## 3. Pre-conditions

1. `src/ed_client_core/protocols.py` defines a minimal `typing.Protocol` interface describing the required lower-layer stream/transport contract.
2. The orchestrator module (`src/ed_client_core/stream.py`) accepts an optional dependency typed against that `Protocol` (defaulting to the real lower-layer transport in production).

---

## 4. Basic Flow (Main Success Scenario)

1. The Maintainer defines a minimal in-memory fake class in `tests/` implementing the required async method signature (without inheriting from any base class or ABC).
2. The Maintainer instantiates the core orchestrator in a unit test, passing the in-memory fake via constructor injection.
3. The unit test iterates over the orchestrator using `async for` (PEP 525) and asserts expected outputs, filtering, and fault-isolation behavior.
4. The Maintainer runs `mypy --strict` and `pytest`.
5. `mypy --strict` statically verifies that the fake satisfies the PEP 544 `Protocol`, and `pytest` completes deterministically in milliseconds with zero network I/O.

---

## 5. Alternative Flows (Extensions)

- **4a. Protocol Signature Mismatch:**
  1. The in-memory fake's method signature drifts from the `Protocol` definition in `protocols.py`.
  2. `mypy --strict` rejects the test fixture before runtime with a structural subtyping error.
  3. The Maintainer updates the fake (or the `Protocol`) to restore contract alignment and re-runs Step 4.
- **2a. Pure Leaf Module Test (No Protocol Needed):**
  1. The Maintainer is testing a pure leaf module (`envelope.py`, `filters.py`, or `hydrator/`).
  2. No `Protocol` or fake is required; the test imports and invokes the pure function directly with plain Python inputs.

---

## 6. Post-conditions

- **Success Guarantee:** Orchestrator behavior is verified deterministically offline with strict static contract checking and zero dependency-injection container boilerplate.
- **Minimal Guarantee:** Any drift between production transport contracts and test fakes is caught statically by `mypy --strict`.
