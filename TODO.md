# TODO: ADR-0002, ADR-0003 & ADR-0004 Implementation Checklist

Ad-hoc task tracker for branch `feat/core-ingestion-pipeline`.

## Process 1: ADR-0002 (Ingestion Invariants, Subpackage Governance & CI Extensions)

- [x] Add `ed-models` and `ed-transport` to `pyproject.toml` (`dependencies`, `[tool.uv.sources]`, MyPy overrides) and run `uv sync --extra dev`.
- [x] Extend `tests/architecture/test_import_graph.py` with strict internal DAG allowlist (`ALLOWED_INTERNAL_IMPORTS`) and `stream.py`-only `ed_transport` rule.
- [x] Extend `tests/architecture/test_facade.py` to enforce zero-logic AST & PEP 562 parity on **all** `__init__.py` files (root + subpackages).
- [x] Extend `tests/architecture/test_topology.py` with zero-state / zero-event-bus identifier guard (`RISK-16`).
- [x] Update `.github/workflows/ci.yml` wheel verification to check all modules and `hydrator/` subpackage inside `dist/*.whl`.

## Process 2: ADR-0003 (Core Ingestion Modules, `hydrator/` Subpackage & Offline Unit Tests)

- [x] Implement `src/ed_client_core/envelope.py` (`unwrap_envelope`, `extract_frame_timestamp`) + `tests/unit/test_envelope.py`.
- [x] Implement `src/ed_client_core/hydrator/{__init__.py, _status.py, _journal.py, _router.py}` + `tests/unit/test_hydrator_{status,journal,router}.py`.
- [x] Implement `src/ed_client_core/filters.py` (`HistoricalFrameFilter` with UTC `datetime` normalization) + `tests/unit/test_filters.py`.
- [x] Implement `src/ed_client_core/protocols.py` (`RawFrameStreamProtocol`) + `src/ed_client_core/stream.py` (`StreamConfig`, `HydratedStream`) + `tests/unit/test_stream.py`.

## Process 3: ADR-0004 (Top-Level Facade Exposure & UX Verification)

- [x] Expose curated 9-symbol Top-Level Facade in `src/ed_client_core/__init__.py` (sorted `__all__`, explicit `as` re-exports).
- [x] Create `tests/unit/test_public_facade_ux.py` verifying exact `__all__` contract, streaming UX recipe, and single-payload seeding UX recipe.
- [x] Update `README.md` with verified Top-Level Facade quickstart recipes.
- [x] Promote `ADR-0002`, `ADR-0003`, `ADR-0004` to `accepted` and update `architecture/adr/README.md` + `CHANGELOG.md`.

## Final Verification

- [x] Run `.venv/bin/python scripts/verify.py` (Ruff lint/format, MyPy `--strict`, all architecture & offline unit tests green).
- [x] Run `uv build --wheel` and verify all modules, `hydrator/`, and `py.typed` exist inside the built `.whl`.
