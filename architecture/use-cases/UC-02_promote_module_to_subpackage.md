---
title: "Use-Case Specification: UC-02 Promote Flat Module to Package-by-Feature Subpackage"
use_case_id: "UC-02"
status: "draft"
version: "1.0.0"
level: "sea_level"
primary_actor: "Core Package Maintainer"
created_at: "2026-12-13"
last_updated_at: "2026-12-13"
---

# Use-Case Specification: UC-02 Promote Flat Module to Package-by-Feature Subpackage

## 1. Brief Description

A core package maintainer detects that a single flat `.py` module has crossed the RFC-0001 promotion threshold and refactors it into a Package-by-Feature subpackage with private `_`-prefixed internal modules while maintaining 100% backward compatibility for all existing callers.

---

## 2. Actors

- **Primary Actor:** Core Package Maintainer.
- **Supporting Actors:** CI Quality Gate (`pytest`, `mypy --strict`, `ruff`).

---

## 3. Pre-conditions

1. An existing flat module (`src/ed_client_core/<name>.py`) satisfies at least one RFC-0001 Section 2.3 promotion trigger: exceeds ~300–400 lines, handles divergent input/parsing mechanics, or exhibits independent reasons to change.
2. An automated test suite covers the module's current public symbols and Top-Level Facade re-exports.

---

## 4. Basic Flow (Main Success Scenario)

1. The Maintainer creates a new subpackage directory `src/ed_client_core/<name>/` and removes the flat `src/ed_client_core/<name>.py` file.
2. The Maintainer splits internal logic strictly by **Package-by-Feature (Functional Cohesion)** into focused `_`-prefixed private modules (~50–150 lines each).
3. The Maintainer creates `src/ed_client_core/<name>/__init__.py`, re-exports every previously public symbol, and declares `__all__` explicitly.
4. The Maintainer confirms `src/ed_client_core/__init__.py` (the Top-Level Facade) continues to re-export all public symbols unchanged.
5. The Maintainer runs the full CI Quality Gate (`pytest`, `mypy --strict`, `ruff`) including public-import regression tests (`RISK-10`).
6. All tests and static checks pass with zero modifications required in downstream consuming packages.

---

## 5. Alternative Flows (Extensions)

- **2a. Sibling Modules Share a Common Type or Exception (`RISK-07`):**
  1. Two or more `_`-prefixed sibling files require the exact same exception class or internal type, risking a circular import.
  2. Per the RFC-0001 Shared-Symbol Exception, the Maintainer extracts only the shared symbol into `_errors.py` or `_types.py` inside the subpackage.
  3. Flow resumes at Step 3.
- **2b. Accidental Package-by-Layer / Junk-Drawer File (`RISK-09`):**
  1. During review, a generic structural file (`_helpers.py`, `_utils.py`, `_classes.py`) or DDD folder (`entities/`, `repositories/`) is detected inside the subpackage.
  2. The PR is blocked until the file is decomposed into cohesive feature-scoped `_`-prefixed modules.
- **5a. Missing Public Re-Export (`RISK-10`):**
  1. The regression import test fails because a previously public symbol is not re-exported in `<name>/__init__.py`.
  2. The Maintainer adds the missing re-export to `<name>/__init__.py` and `__all__`, then re-runs Step 5.

---

## 6. Post-conditions

- **Success Guarantee:** The flat module is cleanly promoted to a cohesive subpackage; every existing caller import (`from ed_client_core import ...` and `from ed_client_core.<name> import ...`) remains 100% unbroken.
- **Minimal Guarantee:** If any public import or static type check fails, the promotion PR is blocked from merging.
