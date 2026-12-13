---
title: "Use-Case Specification: UC-04 Evolve or Deprecate a Top-Level Facade Symbol"
use_case_id: "UC-04"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Core Package Maintainer"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-04 Evolve or Deprecate a Top-Level Facade Symbol

## 1. Brief Description

A core package maintainer adds a new curated public symbol to `src/ed_client_core/__init__.py` or deprecates an existing symbol while upholding explicit `__all__` contracts, zero import-time side effects, `mypy --strict` compatibility, and Semantic Versioning stability.

---

## 2. Actors

- **Primary Actor:** Core Package Maintainer.
- **Supporting Actors:** CI Quality Gate (`pytest`, `mypy --strict`, `ruff`), Downstream Package Maintainers.

---

## 3. Pre-conditions

1. `src/ed_client_core/__init__.py` defines an explicit, sorted `__all__` list with explicit re-export syntax (`from .<mod> import <Symbol> as <Symbol>`).
2. The repository follows Semantic Versioning (`MAJOR.MINOR.PATCH`) in `CHANGELOG.md` and `pyproject.toml`.

---

## 4. Basic Flow (Main Success Scenario — Adding a Public Symbol)

1. The Maintainer verifies that the new symbol is a genuine public entrypoint, configuration type, or public exception (not an internal helper) to prevent facade bloat (`RISK-05`).
2. The Maintainer adds an explicit re-export (`from .<module> import <Symbol> as <Symbol>`) and appends `"<Symbol>"` in alphabetical order to `__all__` in `src/ed_client_core/__init__.py`.
3. The Maintainer confirms `__init__.py` contains zero executable logic or import-time side effects (`RISK-07`).
4. The Maintainer adds a public-import assertion to the test suite verifying `<Symbol>` is importable from `ed_client_core` and present in `ed_client_core.__all__`.
5. The Maintainer runs `ruff`, `mypy --strict`, and `pytest`; all checks pass.
6. The Maintainer records the addition under `### Added` in `CHANGELOG.md` (eligible for a **MINOR** SemVer release).

---

## 5. Alternative Flows (Extensions)

- **1a. Deprecating or Removing an Existing Public Symbol:**
  1. Instead of deleting the symbol immediately in a `MINOR` or `PATCH` release, the Maintainer retains the re-export and emits a `DeprecationWarning` documenting the replacement symbol and target removal version.
  2. The Maintainer logs the deprecation under `### Deprecated` in `CHANGELOG.md`.
  3. Removal of the symbol from `__all__` occurs only in the next **MAJOR** release.
- **2a. Wildcard Import or Implicit Re-Export Detected (`RISK-04`):**
  1. `ruff` (`F403`/`F405`) or `mypy --strict` (`--no-implicit-reexport`) fails on `__init__.py`.
  2. The Maintainer replaces the wildcard or bare import with explicit `as` re-export syntax and updates `__all__`, then re-runs Step 5.
- **3a. Optional Heavy Dependency Added (PEP 562 Lazy Loading):**
  1. Importing the new symbol eagerly would pull in a heavy optional dependency on every `import ed_client_core`.
  2. The Maintainer defers loading via module-level `__getattr__` (PEP 562) while keeping static type hints behind `if TYPE_CHECKING:`.
  3. Flow resumes at Step 4.

---

## 6. Post-conditions

- **Success Guarantee:** The Top-Level Facade remains minimal, side-effect-free, strictly typed under `mypy --strict`, and SemVer-compliant for all downstream consumers.
- **Minimal Guarantee:** Any wildcard import, missing `__all__` entry, or implicit re-export violation is blocked by CI prior to merge.
