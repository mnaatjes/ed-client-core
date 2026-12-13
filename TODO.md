# TODO: ADR-0001 Implementation Checklist

Ad-hoc task tracker for implementing [ADR-0001](architecture/adr/0001_flat_modular_packaging_and_automated_governance_ci.md) on branch `feat/adr-0001-packaging-and-governance-ci`.

## Packaging & Package Root

- [x] Create `pyproject.toml` (PEP 508/517/518/621, `hatchling`, Ruff, MyPy `--strict`, Pytest).
- [x] Create minimal `src/ed_client_core/__init__.py` Top-Level Facade (`__version__`, sorted `__all__`).
- [x] Create PEP 561 marker `src/ed_client_core/py.typed`.

## Automated Architecture Test Suite (`tests/architecture/`)

- [x] Create `tests/architecture/test_facade.py` (zero-logic AST, side-effect-free import, sorted `__all__` + `as` re-exports on root & subpackages, <= 15 symbol cap, PEP 562 `__dir__` parity).
- [x] Create `tests/architecture/test_topology.py` (single `src/` root, `py.typed`, `_`-prefixed subpackage internals, 400/200 SLOC caps, banned junk-drawer/DDD names, >= 2-sibling Shared-Symbol Exception).
- [x] Create `tests/architecture/test_import_graph.py` (strict DAG / zero cycles, leaf module isolation from `stream`, banned network/transport imports in leaf modules).
- [x] Create `tests/architecture/test_dependencies.py` (PEP 508 direct dependency verification via `tomllib` + `sys.stdlib_module_names`, zero forbidden/upward dependencies).

## Offline Unit-Test Guard (`tests/unit/`)

- [x] Create `tests/unit/conftest.py` autouse socket-blocking fixture (`UC-03`).
- [x] Create `tests/unit/test_offline_socket_guard.py` verifying real network sockets are blocked.

## Verification Script & CI/CD

- [x] Create `scripts/verify.py` unified local/CI quality gate runner.
- [x] Create `.pre-commit-config.yaml`.
- [x] Create `.github/workflows/ci.yml` (Ruff, MyPy, Pytest, `uv build` wheel `py.typed` check).

## Governance & Verification

- [x] Promote `ADR-0001` status to `accepted` and update `architecture/adr/README.md` + `CHANGELOG.md`.
- [x] Run `uv sync --extra dev` and `.venv/bin/python scripts/verify.py` (all gates green).
- [x] Run `uv build` and verify `py.typed` is packaged inside the built `.whl`.
- [x] Commit, push branch, and open PR #2 on `mnaatjes/ed-client-core`.
