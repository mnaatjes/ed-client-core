# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.1] - 2026-12-30

### Added
- Added `.importlinter` inward layering contract (`FAC-09`) and `tests/architecture/test_facade_invariants.py` (`FAC-01`, `FAC-09`, `FAC-10`, `#9`).

### Changed
- Bumped `ed-models` dependency to `v0.2.2` and `ed-transport` dependency to `v0.3.1` (`#9`).

## [0.2.0] - 2026-12-17

### Added
- Added frozen `GameProcessEvent` control-plane DTO, `hydrate_game_process_payload()`, and `telemetry.lifecycle` hydration in `hydrate_control_frame()`, re-exported from `ed_client_core` ([ADR 0006](architecture/adr/0006_game_process_control_plane_dto_and_lifecycle_hydration.md), [SDD 0001](architecture/designs/0001_game_process_event_hydration_and_status_client_design.md), `#7`).
- Added `HydratedStream.get_game_process_status()` for point-in-time `GET /api/v1/system/game-process` queries and added `telemetry.lifecycle` to malformed control-frame filtering.

## [0.1.1] - 2026-12-14

### Added
- Added `ed_client_core.control` defining frozen control-plane DTOs (`StreamConnectedEvent`, `FileDeltaEvent`, `TelemetryAuditEvent`) and `hydrate_control_frame()`, re-exported from `ed_client_core` (ADR-0005).
- Updated `HydratedStream` to route SSE control-plane frames cleanly into typed control DTOs prior to historical filtering and game-event hydration, eliminating `event='connected'` leakage into `JournalEvent`.
- Updated `extract_frame_timestamp()` in `envelope.py` to prefer inner unwrapped game-event `timestamp` over outer server emission `timestamp`, ensuring `HistoricalFrameFilter` accurately drops pre-connection replay bursts.
- Upgraded pinned `ed-transport` dependency to `v0.2.1` (RFC 7807 `ProblemDetailsDTO` and `TransportHttpError`).

## [0.1.0] - 2026-12-13

### Added

- Initialized `ed-client-core` repository with standard `.gitignore`, `README.md`, and Unified Process `architecture/` governance scaffold.
- Authored Inception RFC `architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md` documenting Flat Modular Library + Top-Level Facade best practices, Core Ingestion Package architecture, and governing Python PEPs.
- Expanded RFC-0001 (Sections 2.3 and 2.4) with Python Package/Module/Subpackage terminology, Module-to-Subpackage promotion invariants, Package-by-Feature rules, Top-Level Facade (`__init__.py`) invariants (including PEP 562), and a `hydrator/` subpackage directory topology example.
- Scoped `architecture/risk/risk-list.md` strictly to 11 non-business-logic Flat Modular Core Architecture and Top-Level Facade risks (`RISK-01`–`RISK-11`, ranked by $RE$).
- Authored 4 non-business-logic architectural RUP Use-Case Specifications (`UC-01`–`UC-04`) under `architecture/use-cases/` covering Top-Level Facade consumption, Module-to-Subpackage promotion, PEP 544 Protocol test injection, and Facade symbol evolution/deprecation.
- Drafted and accepted MADR 3.0 `architecture/adr/0001_flat_modular_packaging_and_automated_governance_ci.md` mapping every invariant across `RFC-0001`, `RISK-01`–`RISK-11`, and `UC-01`–`UC-04` to `pyproject.toml`, `ruff`, `mypy --strict`, `tests/architecture/` AST tests, `scripts/verify.py`, and GitHub Actions CI.
- Implemented ADR-0001 governance scaffold: `pyproject.toml`, minimal `src/ed_client_core/` Top-Level Facade + PEP 561 `py.typed`, `tests/architecture/` (`test_facade.py`, `test_topology.py`, `test_import_graph.py`, `test_dependencies.py`), offline socket-blocking guard in `tests/unit/`, `scripts/verify.py`, `.pre-commit-config.yaml`, and `.github/workflows/ci.yml`.
- Authored `architecture/rfcs/0002_core_ingestion_pipeline_processes.md` specifying Stages 3–5 business logic (`envelope.py`, `hydrator/` subpackage, `filters.py`), integration seam (`protocols.py`, `stream.py`), PEP 508 dependencies (`ed-models`, `ed-transport`), Top-Level Facade exports, and ADR-0001 compatibility.
- Added 6 RFC-0002 ingestion pipeline risks (`RISK-12`–`RISK-17`) to `architecture/risk/risk-list.md` and authored 3 ingestion RUP Use-Case Specifications (`UC-05`–`UC-07`) under `architecture/use-cases/`.
- Drafted and accepted 3 sequential MADR 3.0 implementation ADRs (`ADR-0002` governance/CI extensions, `ADR-0003` module/subpackage design & offline test matrices, `ADR-0004` Top-Level Facade exposure & UX verification) and indexed them in `architecture/adr/README.md`.
- Implemented the full `ed-client-core` ingestion pipeline (`envelope.py`, `hydrator/` subpackage, `filters.py`, `protocols.py`, `stream.py`), curated 9-symbol Top-Level Facade (`__init__.py`), extended ADR-0002 architecture tests & CI wheel checks, and 28 offline unit/UX tests (41 tests total passing via `scripts/verify.py`).
- Pinned `ed-transport` to `v0.2.0` in `pyproject.toml` and wired `StreamConfig.api_key` to `create_async_transport_client(default_headers=...)` in `stream.py` (preserving zero-auth default when `api_key=None`).
- Initialized Barry Boehm Master Risk Register in `architecture/risk/risk-list.md`.
