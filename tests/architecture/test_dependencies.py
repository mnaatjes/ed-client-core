"""Automated governance tests for PEP 508 dependency discipline (ADR-0001)."""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"
PKG_ROOT = REPO_ROOT / "src" / "ed_client_core"

FORBIDDEN_DEPENDENCIES = {
    "ed-event-client",
    "ed-integration-smoke",
    "ed-state-client",
    "ed-telemetry",
    "ed-ui",
}


def _normalize_dep_name(spec: str) -> str:
    match = re.match(r"^[A-Za-z0-9_.-]+", spec.strip())
    assert match is not None, f"Invalid PEP 508 dependency string: {spec!r}"
    return match.group(0).lower().replace("_", "-")


def _declared_runtime_dependencies() -> set[str]:
    data = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    raw_deps: list[str] = data.get("project", {}).get("dependencies", [])
    return {_normalize_dep_name(dep) for dep in raw_deps}


def test_no_forbidden_or_upward_dependencies() -> None:
    """Enforce RFC 3.1 / RISK-11: forbid ed-telemetry and higher-level packages."""
    declared = _declared_runtime_dependencies()
    overlap = declared & FORBIDDEN_DEPENDENCIES
    assert not overlap, f"Forbidden upward/daemon dependencies declared: {sorted(overlap)}"


def test_all_third_party_imports_are_directly_declared() -> None:
    """Enforce PEP 508 / RISK-08: every third-party import in src/ is declared in pyproject.toml."""
    declared_import_names = {d.replace("-", "_") for d in _declared_runtime_dependencies()}
    stdlib = sys.stdlib_module_names

    for py_file in PKG_ROOT.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in stdlib and top != "ed_client_core":
                        assert top in declared_import_names, (
                            f"Undeclared third-party import {top!r} in {py_file}"
                        )
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top not in stdlib and top != "ed_client_core":
                    assert top in declared_import_names, (
                        f"Undeclared third-party import {top!r} in {py_file}"
                    )
