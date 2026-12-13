---
title: "Use-Case Specification: UC-01 Import Public API via Top-Level Facade"
use_case_id: "UC-01"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Downstream Package Maintainer"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-01 Import Public API via Top-Level Facade

## 1. Brief Description

A downstream package maintainer declares `ed-client-core` as a direct dependency (PEP 508), imports curated public symbols directly from the Top-Level Facade (`ed_client_core`), and verifies strict static type resolution via PEP 561 without navigating internal module paths.

---

## 2. Actors

- **Primary Actor:** Downstream Package Maintainer (authoring a consuming package).
- **Supporting Actors:** Python Package Manager (`uv` / `pip`), Static Type Checker (`mypy --strict`).

---

## 3. Pre-conditions

1. `ed-client-core` is installed in the downstream virtual environment via a valid PEP 508 dependency declaration in the downstream `pyproject.toml`.
2. `ed-client-core` ships an explicit `__all__` export list in `src/ed_client_core/__init__.py` and a PEP 561 `src/ed_client_core/py.typed` marker.

---

## 4. Basic Flow (Main Success Scenario)

1. The Downstream Package Maintainer adds `ed-client-core` to `dependencies` in the consuming package's `pyproject.toml`.
2. The Downstream Package Maintainer writes a single flat import targeting the Top-Level Facade (e.g., `from ed_client_core import <PublicSymbol>`).
3. Python resolves the symbol through `ed_client_core/__init__.py` without requiring the caller to know whether the symbol lives in a single module or a nested subpackage.
4. The Downstream Package Maintainer runs `mypy --strict` against the consuming package.
5. The Static Type Checker detects `py.typed` (PEP 561), validates all imported signatures strictly, and exits with zero type errors.

---

## 5. Alternative Flows (Extensions)

- **2a. Direct Primitive Import (Advanced / Test Usage):**
  1. The Maintainer needs a pure leaf primitive from a specific public module or subpackage (e.g., `from ed_client_core.<submodule> import <PublicFunction>`).
  2. Python resolves the symbol cleanly through the submodule's public `__all__` surface.
  3. Flow resumes at Step 4.
- **2b. Attempted Private Module Bypass (Violation — `RISK-06`):**
  1. The Maintainer attempts to import a `_`-prefixed internal module (e.g., `from ed_client_core.<subpackage>._internal import ...`).
  2. Linting / code review flags the private cross-package import as a boundary violation.
  3. The Maintainer replaces the import with the supported public symbol from the Top-Level Facade or requests a formal public API addition.
- **5a. Missing `py.typed` Marker or Unexported Symbol (`RISK-05`):**
  1. `mypy --strict` fails with `import-not-found`, `attr-defined`, or implicit `Any` errors.
  2. The Maintainer files a defect against `ed-client-core` to restore `py.typed` or explicit `__all__` exports.

---

## 6. Post-conditions

- **Success Guarantee:** The downstream package consumes `ed-client-core` exclusively through its documented public facade with 100% strict static type verification and zero coupling to private `_`-prefixed internals.
- **Minimal Guarantee:** Any boundary violation (private import or missing type marker) is caught before merge by static analysis or linting.
