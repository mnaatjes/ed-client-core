"""Automated governance tests for Flat Modular Core topology & naming (ADR-0001)."""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
PKG_ROOT = SRC_DIR / "ed_client_core"

MAX_FLAT_MODULE_LINES = 400
MAX_PRIVATE_SUBPACKAGE_LINES = 200
BANNED_STEMS = {
    "adapters",
    "classes",
    "controllers",
    "dedup",
    "dispatcher",
    "entities",
    "event_bus",
    "helpers",
    "ports",
    "projection",
    "reducer",
    "reducers",
    "repositories",
    "state_engine",
    "state_store",
    "utils",
}
SHARED_SYMBOL_EXCEPTION_FILES = {"_errors.py", "_types.py"}


def test_single_namespace_root_and_pep561_marker() -> None:
    """Enforce RFC 2.1 / PEP 420 / PEP 561 / RISK-09: single src/ package with py.typed."""
    top_level_dirs = [
        p for p in SRC_DIR.iterdir() if p.is_dir() and not p.name.endswith(".egg-info")
    ]
    assert [p.name for p in top_level_dirs] == ["ed_client_core"], (
        f"Expected single top-level package under src/, found {[p.name for p in top_level_dirs]}"
    )
    assert (PKG_ROOT / "__init__.py").is_file(), "PEP 420: regular package requires __init__.py"
    assert (PKG_ROOT / "py.typed").is_file(), "PEP 561: py.typed marker is missing"


def test_subpackage_internals_are_private_prefixed() -> None:
    """Enforce RFC 2.3 / RISK-01: every non-__init__.py file inside a subpackage starts with _."""
    for py_file in PKG_ROOT.rglob("*.py"):
        rel = py_file.relative_to(PKG_ROOT)
        if len(rel.parts) > 1 and py_file.name != "__init__.py":
            assert py_file.name.startswith("_"), (
                f"Subpackage internal module must be underscore-prefixed: {rel}"
            )


def test_module_size_promotion_caps() -> None:
    """Enforce RFC 2.3 / RISK-03 / UC-02: <= 400 lines flat module, <= 200 lines private file."""
    for py_file in PKG_ROOT.rglob("*.py"):
        line_count = len(py_file.read_text(encoding="utf-8").splitlines())
        rel = py_file.relative_to(PKG_ROOT)
        if len(rel.parts) == 1:
            assert line_count <= MAX_FLAT_MODULE_LINES, (
                f"Flat module {rel} has {line_count} lines (cap {MAX_FLAT_MODULE_LINES}); "
                "promote to a Package-by-Feature subpackage per RFC-0001 Sec 2.3."
            )
        elif py_file.name != "__init__.py":
            assert line_count <= MAX_PRIVATE_SUBPACKAGE_LINES, (
                f"Private module {rel} has {line_count} lines (cap {MAX_PRIVATE_SUBPACKAGE_LINES})."
            )


def test_package_by_feature_naming_and_shared_symbol_exception() -> None:
    """Enforce RFC 2.3 / RISK-10 / UC-02: ban junk-drawer/DDD names; verify _errors/_types >= 2."""
    for path in PKG_ROOT.rglob("*"):
        if path.name == "__pycache__" or "__pycache__" in path.parts:
            continue
        stem = path.stem if path.is_file() else path.name
        normalized = stem.lstrip("_").lower()
        assert normalized not in BANNED_STEMS, (
            f"Banned Package-by-Layer / junk-drawer name detected: {path.relative_to(PKG_ROOT)}"
        )

    for subpkg_dir in (p for p in PKG_ROOT.iterdir() if p.is_dir() and p.name != "__pycache__"):
        for exc_name in SHARED_SYMBOL_EXCEPTION_FILES:
            exc_file = subpkg_dir / exc_name
            if not exc_file.is_file():
                continue
            target_mod = exc_file.stem
            importers = 0
            for sibling in subpkg_dir.glob("*.py"):
                if sibling.name in {"__init__.py", exc_name}:
                    continue
                tree = ast.parse(sibling.read_text(encoding="utf-8"), filename=str(sibling))
                imports_target = any(
                    isinstance(node, ast.ImportFrom) and node.module == target_mod
                    for node in ast.walk(tree)
                )
                if imports_target:
                    importers += 1
            assert importers >= 2, (
                f"Shared-Symbol Exception violation: {exc_file.relative_to(PKG_ROOT)} is imported "
                f"by only {importers} sibling(s) (requires >= 2)."
            )
