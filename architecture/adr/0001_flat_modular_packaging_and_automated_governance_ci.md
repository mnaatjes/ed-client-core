---
title: "ADR-0001: Flat Modular Packaging (pyproject.toml), Automated Architecture Tests, and CI/CD Governance"
adr_id: "ADR-0001"
status: "accepted"
authors: ["@mnaatjes"]
tags: ["architecture", "adr", "madr", "pyproject", "ci-cd", "governance", "pytest", "ruff", "mypy"]
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
related_rfcs: ["architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md"]
related_use_cases:
  - "architecture/use-cases/UC-01_import_public_facade_api.md"
  - "architecture/use-cases/UC-02_promote_module_to_subpackage.md"
  - "architecture/use-cases/UC-03_inject_protocol_fake_for_unit_testing.md"
  - "architecture/use-cases/UC-04_evolve_or_deprecate_facade_symbol.md"
supersedes: []
---

# ADR-0001: Flat Modular Packaging (`pyproject.toml`), Automated Architecture Tests, and CI/CD Governance

## 1. Context and Problem Statement

`RFC-0001`, `architecture/risk/risk-list.md` (`RISK-01`–`RISK-11`), and `architecture/use-cases/` (`UC-01`–`UC-04`) establish strict architectural invariants for `ed-client-core` as a **Flat Modular Core Package with a Top-Level Facade (`__init__.py`)**:

- Single namespace root (`src/ed_client_core/`) with PEP 561 `py.typed`.
- Zero logic and zero import-time side effects inside `__init__.py`.
- Curated, sorted `__all__` with explicit `as` re-exports and banned wildcard imports.
- Module-to-Subpackage promotion thresholds ($\le 400$ lines per flat module) and Package-by-Feature naming (banning junk-drawer files like `_helpers.py` or DDD layer folders).
- Acyclic sibling imports and PEP 508 direct dependency discipline with zero upward/forbidden dependencies.
- Offline unit testability via PEP 544 `Protocol` seams.

Without automated enforcement, these invariants will inevitably decay during routine feature work and PR reviews. We need a binding architectural decision establishing our `pyproject.toml` baseline, complimentary verification scripts (`scripts/`), automated architecture test suite (`tests/architecture/`), and CI/CD pipeline (`.github/workflows/ci.yml`) so every documented invariant is mechanically verified on every local run and pull request.

---

## 2. Decision Drivers

1. **Zero Drift Between Docs and Code:** Every invariant in `RFC-0001`, `RISK-01`–`RISK-11`, and `UC-01`–`UC-04` must map to at least one automated check.
2. **Local–CI Parity:** Running `.venv/bin/python scripts/verify.py` locally must execute the exact same sequence of quality gates as GitHub Actions CI.
3. **Proportional Tooling (Low Overhead):** Avoid heavyweight enterprise linters or Hexagonal-only frameworks where built-in `ruff`, `mypy --strict`, and lightweight Python AST/import tests in `pytest` enforce Flat Modular Core rules directly and deterministically.
4. **Fast Feedback Loops:** Architecture governance checks must run offline in under 3 seconds.

---

## 3. Considered Options

1. **Option 1: Unified Governance Stack (`pyproject.toml` + `ruff` + `mypy --strict` + `tests/architecture/` AST Suite + `scripts/verify.py` + GitHub Actions CI)** *(Recommended)*
   - Combines standard Python packaging/linting/typing configuration in `pyproject.toml` with targeted `pytest` AST and import-graph tests under `tests/architecture/`, orchestrated identically by `scripts/verify.py` locally and in `.github/workflows/ci.yml`.
2. **Option 2: Manual PR Review Checklist Only**
   - Relies on human reviewers to catch wildcard imports, `__all__` drift, module bloat, junk-drawer filenames, and circular imports. Rejected due to high regression probability and cognitive load.
3. **Option 3: Hexagonal-Only External Linter (`import-linter` Only, No Custom AST Tests)**
   - Enforces coarse layer boundaries, but cannot verify Flat Modular Core invariants such as `__init__.py` zero-logic/zero-side-effect rules, `__all__` size caps, `_`-prefixed subpackage naming, banned junk-drawer filenames, or 400-line promotion caps.

---

## 4. Decision Outcome

**Chosen Option:** **Option 1 — Unified Governance Stack (`pyproject.toml` + `ruff` + `mypy --strict` + `tests/architecture/` + `scripts/verify.py` + GitHub Actions CI).**

### 4.1 Complete Invariant-to-Enforcement Traceability Matrix

Every rule derived from `RFC-0001`, `RISK-01`–`RISK-11`, and `UC-01`–`UC-04` is enforced as follows:

| Source Traceability | Architectural Invariant | Enforcement Tool(s) | Exact Automated Check |
| :--- | :--- | :--- | :--- |
| **RFC 2.1, PEP 420, PEP 561, `RISK-09`, `UC-01`** | Single `src/ed_client_core/` namespace root + `__init__.py` + `py.typed` marker | `pyproject.toml` + `tests/architecture/test_topology.py` | Hatchling `packages = ["src/ed_client_core"]`; pytest asserts exactly 1 top-level package under `src/`, `__init__.py` exists, and `src/ed_client_core/py.typed` exists. |
| **RFC 2.4, PEP 8, PEP 562, `RISK-04`, `UC-04`** | No wildcard imports (`from .mod import *`), sorted `__all__`, explicit `as` re-exports, and PEP 562 `__dir__` / deprecation parity | `ruff` + `mypy --strict` + `tests/architecture/test_facade.py` | Ruff `F403`, `F405`, `RUF022` (unsorted `__all__`); MyPy `implicit_reexport = false`; pytest AST test validates **both** root and promoted subpackage `__init__.py` files declare sorted `__all__` matching explicit re-exports, asserts `__dir__` accompanies any PEP 562 `__getattr__`, and requires `pytest.warns(DeprecationWarning)` tests for deprecated symbols. |
| **RFC 2.4, `RISK-07`, `UC-04`** | Zero executable logic & zero import-time side effects in `__init__.py` | `tests/architecture/test_facade.py` | AST check asserts `__init__.py` top-level nodes are strictly docstring, `ImportFrom`, `Assign` (`__all__`/`__version__`), optional `if TYPE_CHECKING:`, and optional PEP 562 `__getattr__`/`__dir__`—no classes, arbitrary functions, or calls. Subprocess test runs `python -c "import ed_client_core"` verifying zero stdout/stderr/logging/socket side effects. |
| **RFC 2.4, `RISK-05`, `UC-04`** | Curated minimal Top-Level Facade surface area ($\le 15$ public symbols, zero `_`-prefixed exports) | `tests/architecture/test_facade.py` | Pytest imports `ed_client_core` and asserts `len(ed_client_core.__all__) <= 15` and `all(not name.startswith("_") for name in ed_client_core.__all__)`. |
| **RFC 2.3, `RISK-01`, `UC-01`** | Private `_`-prefixed internal modules inside subpackages; no facade bypass | `tests/architecture/test_topology.py` + `ruff` | Pytest walks all subpackages under `src/ed_client_core/*/` and asserts every `.py` file other than `__init__.py` starts with `_`. Ruff `SLF001` + AST import check flags private `_`-module cross-imports. |
| **RFC 2.3, `RISK-03`, `UC-02`** | Flat module size cap ($\le 400$ SLOC) and private subpackage file cap ($\le 200$ SLOC) | `tests/architecture/test_topology.py` | Pytest counts lines per `.py` file under `src/ed_client_core/` and fails with an explicit Module $\to$ Subpackage promotion reminder if any flat module exceeds 400 lines or any `_`-prefixed internal module exceeds 200 lines. |
| **RFC 2.3, `RISK-10`, `UC-02`** | Package-by-Feature naming; ban junk-drawer/DDD names; verify Shared-Symbol Exception | `tests/architecture/test_topology.py` | Pytest checks all module/directory stems under `src/ed_client_core/` (stripping leading `_`) against banned set `{"helpers", "utils", "classes", "controllers", "entities", "repositories", "ports", "adapters"}`. If `_errors.py` or `_types.py` exists in a subpackage, AST check asserts $\ge 2$ sibling modules in that subpackage import from it. |
| **RFC 2.3, `RISK-06`, `UC-02`** | Non-breaking public imports across Module $\to$ Subpackage promotion | `tests/architecture/test_facade.py` | Pytest asserts every symbol listed in `ed_client_core.__all__` is importable from `ed_client_core` and every promoted subpackage's `__init__.py` declares `__all__` and re-exports its public API. |
| **RFC 2.2 & 2.3, `RISK-02`, `UC-02`** | Zero circular imports (strict DAG) & pure leaf module I/O isolation | `tests/architecture/test_import_graph.py` | Pytest builds a directed import graph via Python's `ast` module across `src/ed_client_core/` and asserts zero cycles (strict DAG), asserts pure leaf modules (`envelope`, `filters`, `hydrator`) never import orchestrator `stream`, and bans network/transport imports (`ed_transport`, `httpx`, `aiohttp`, `socket`, `urllib`) inside pure leaf modules. |
| **RFC 3.1, PEP 508, `RISK-08`, `RISK-11`** | Direct Dependency Rule & zero upward/forbidden dependencies | `pyproject.toml` + `tests/architecture/test_dependencies.py` | Pytest parses `pyproject.toml` via `tomllib`, excludes `sys.stdlib_module_names`, and asserts: (1) forbidden packages (`ed-telemetry`, `ed-state-client`, `ed-event-client`, `ed-ui`, `ed-integration-smoke`) are absent; (2) every third-party `import` in `src/` is directly declared in `[project].dependencies`. |
| **RFC 2.2 & 5, PEP 544, PEP 525, `UC-03`** | Protocol structural subtyping & guaranteed offline unit testing | `mypy --strict` + `pytest` (`pytest-asyncio` + socket guard) | `mypy --strict` statically validates test fakes satisfy `protocols.py` `Protocol` signatures; an autouse socket-blocking fixture in `tests/unit/conftest.py` (or `pytest-socket --disable-socket`) mechanically blocks real network sockets during unit tests. |
| **RFC 5, PEP 517/518/621** | Standard `pyproject.toml` packaging & wheel build integrity | `pyproject.toml` + `scripts/verify.py` + CI | `[build-system]` uses `hatchling`; CI validates `uv build` produces a valid wheel containing `py.typed`. |

---

### 4.2 `pyproject.toml` Baseline Contract

When construction begins, `pyproject.toml` will codify:

- **PEP 517 / 518 Build System:** `hatchling` with `[tool.hatch.build.targets.wheel] packages = ["src/ed_client_core"]`.
- **PEP 621 Project Metadata:** `requires-python = ">=3.13"` and PEP 508 `dependencies` strictly limited to direct lower-layer runtime dependencies.
- **Dev Dependency Group:** `ruff`, `mypy`, `pytest`, `pytest-asyncio`, `pytest-cov`, `pre-commit`.
- **Ruff Configuration:** `select = ["E", "F", "W", "I", "B", "UP", "RUF", "SLF"]` (enforcing `F403`/`F405` no wildcards, `RUF022` sorted `__all__`, `SLF001` private member access, `I` import sorting, `UP` modern Python syntax).
- **MyPy Configuration:** `strict = true`, `implicit_reexport = false`, `warn_unreachable = true`, `disallow_any_generics = true`.
- **Pytest Configuration:** `testpaths = ["tests"]`, `asyncio_mode = "strict"`.

---

### 4.3 `scripts/verify.py` & CI/CD Pipeline Architecture

A single deterministic script, `scripts/verify.py`, serves as both the local developer gate and the CI execution entrypoint:

```mermaid
flowchart LR
    Trigger["Local Run / PR / Push to main"] --> S1["1. Ruff Lint & Format Check<br/>(F403, F405, RUF022, SLF001)"]
    S1 --> S2["2. MyPy Strict Typing<br/>(PEP 561, PEP 544, no-implicit-reexport)"]
    S2 --> S3["3. Pytest Architecture Suite<br/>(tests/architecture/: Facade, Topology, DAG, Deps)"]
    S3 --> S4["4. Pytest Unit Suite<br/>(tests/unit/: Offline Protocol Tests)"]
    S4 --> S5["5. Wheel Build Smoke Check<br/>(CI only: uv build + py.typed check)"]
```

- **Local Gate:** `.venv/bin/python scripts/verify.py` runs Steps 1–4 and exits non-zero on the first failing gate.
- **Pre-Commit Hooks (`.pre-commit-config.yaml`):** Runs trailing whitespace, EOF newline, YAML/TOML syntax validation, `ruff`, and `ruff-format` before commit.
- **GitHub Actions (`.github/workflows/ci.yml`):** Triggers on `pull_request` and `push` to `main`, installs via `uv sync --frozen`, runs `scripts/verify.py`, and verifies wheel packaging (`uv build`) including `py.typed` presence inside the built wheel.

---

### 4.4 Consequences

#### Positive Consequences
- **100% Automated Traceability:** All 11 risks in `risk-list.md` and all 4 architectural use-cases (`UC-01`–`UC-04`) are verified mechanically on every PR.
- **Zero Hexagonal Boilerplate:** Enforces Flat Modular Core invariants cleanly using Python's built-in `ast` and `tomllib` modules inside `pytest`, with zero heavyweight custom frameworks.
- **Identical Local & CI Execution:** Eliminates "works on my machine" CI surprises via `scripts/verify.py`.

#### Negative Consequences
- **Upfront Test Authoring:** Writing `tests/architecture/` (`test_facade.py`, `test_topology.py`, `test_import_graph.py`, `test_dependencies.py`) adds ~150–200 lines of test code during initial scaffolding before feature code is written.
- **Strict Promotion Discipline:** Developers cannot defer refactoring an oversized (>400-line) module without explicitly adjusting or satisfying the promotion test.

---

## 5. Validation & Touchpoints

Once this ADR transitions from `draft` to `accepted` and `SDD-0001` is approved, construction will create the following governance touchpoints:

1. `pyproject.toml` — PEP 508/517/518/621 metadata, Ruff, MyPy (`strict`), and Pytest configuration.
2. `scripts/verify.py` — Unified local and CI quality gate runner.
3. `tests/architecture/test_facade.py` — Enforces `__init__.py` zero-logic AST, side-effect-free import, sorted `__all__`, symbol cap ($\le 15$), and re-export integrity.
4. `tests/architecture/test_topology.py` — Enforces single `src/` root, `py.typed`, `_`-prefixed subpackage internals, 400/200 SLOC caps, and banned junk-drawer/layer filenames.
5. `tests/architecture/test_import_graph.py` & `tests/architecture/test_dependencies.py` — Enforces acyclic internal imports (DAG), PEP 508 direct dependencies, and zero forbidden/upward dependencies.
6. `.pre-commit-config.yaml` & `.github/workflows/ci.yml` — Automated commit and PR CI/CD enforcement.
