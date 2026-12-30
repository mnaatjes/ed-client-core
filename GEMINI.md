# Context & Developer Guide: `ed-client-core`

Core telemetry ingestion library (envelope unwrapping, ed-models hydration, historical frame filtering) for Elite Dangerous clients

## Tooling & Verification Commands

```bash
.venv/bin/ruff check .
.venv/bin/mypy src/ scripts/ tests/
.venv/bin/lint-imports
.venv/bin/pytest
```

## Public Surfaces & Availability

* **Python Interpreter:** `.venv/bin/python` (`Python >=3.13`)
* **Facade (`__all__`):** 13 exports (`FileDeltaEvent, GameProcessEvent, HistoricalFrameFilter, HydratedStream, RawFrameStreamProtocol, StreamConfig`, ...)
* **CLI:** None
* **MCP:** None

## Key Documentation Paths

* `architecture/README.md`
* `architecture/adr/0001_flat_modular_packaging_and_automated_governance_ci.md`
* `architecture/adr/0002_ingestion_pipeline_invariants_and_ci_enforcement.md`
* `architecture/adr/0003_core_ingestion_modules_and_subpackages_design_and_testing.md`
* `architecture/adr/0004_top_level_facade_exposure_and_ux_verification.md`
