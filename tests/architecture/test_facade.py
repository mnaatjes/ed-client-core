"""Automated governance tests for Top-Level and Subpackage Facades (ADR-0001)."""

from __future__ import annotations

import ast
import importlib
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PKG_ROOT = REPO_ROOT / "src" / "ed_client_core"
MAX_FACADE_EXPORTS = 15


def _iter_facade_files() -> list[Path]:
    return sorted(PKG_ROOT.rglob("__init__.py"))


def _extract_all_list(tree: ast.Module) -> list[str] | None:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    if isinstance(node.value, (ast.List, ast.Tuple)):
                        items: list[str] = []
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                items.append(elt.value)
                        return items
    return None


def test_facades_declare_sorted_all_and_explicit_reexports() -> None:
    """Enforce RFC 2.4 / RISK-04 / UC-04: sorted __all__, no wildcards, explicit `as` re-exports."""
    for init_file in _iter_facade_files():
        tree = ast.parse(init_file.read_text(encoding="utf-8"), filename=str(init_file))
        all_exports = _extract_all_list(tree)
        assert all_exports is not None, f"{init_file} must declare an explicit __all__ list"
        assert all_exports == sorted(all_exports), f"__all__ in {init_file} must be sorted"

        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    assert alias.name != "*", f"Wildcard import forbidden in {init_file}"
                    assert alias.asname is not None, (
                        f"Explicit re-export syntax (`import X as X`) required in {init_file}: "
                        f"{alias.name}"
                    )


def test_all_facades_contain_zero_logic_and_pep562_parity() -> None:
    """Enforce RFC 2.4 / ADR-0002 / RISK-07: zero logic in all __init__.py files."""
    allowed_assigns = {"__all__", "__version__"}

    for init_file in _iter_facade_files():
        tree = ast.parse(init_file.read_text(encoding="utf-8"), filename=str(init_file))
        defined_funcs: set[str] = set()

        for idx, node in enumerate(tree.body):
            if (
                idx == 0
                and isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                continue
            if isinstance(node, ast.ImportFrom):
                continue
            if isinstance(node, ast.Assign):
                targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
                assert targets and all(t in allowed_assigns for t in targets), (
                    f"Disallowed assignment in {init_file}: {targets}"
                )
                continue
            if isinstance(node, ast.If):
                is_type_checking = (
                    isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING"
                )
                assert is_type_checking, f"Only `if TYPE_CHECKING:` allowed in {init_file}"
                continue
            if isinstance(node, ast.FunctionDef) and node.name in {"__getattr__", "__dir__"}:
                defined_funcs.add(node.name)
                continue
            raise AssertionError(
                f"Disallowed top-level node {type(node).__name__} in {init_file} "
                "(zero-logic invariant)"
            )

        if "__getattr__" in defined_funcs:
            assert "__dir__" in defined_funcs, (
                f"PEP 562: __dir__ must accompany __getattr__ in {init_file}"
            )


def test_root_facade_curated_surface_and_importability() -> None:
    """Enforce RFC 2.4 / RISK-05 / RISK-06: <= 15 public exports, no private names."""
    pkg = importlib.import_module("ed_client_core")
    exports: list[str] = list(pkg.__all__)
    assert len(exports) <= MAX_FACADE_EXPORTS, (
        f"Top-Level Facade exceeds curated cap ({len(exports)} > {MAX_FACADE_EXPORTS})"
    )
    for name in exports:
        if name != "__version__":
            assert not name.startswith("_"), f"Private symbol {name!r} must not be in __all__"
        assert hasattr(pkg, name), f"Symbol {name!r} in __all__ is not defined on ed_client_core"


def test_root_facade_import_has_zero_side_effects() -> None:
    """Enforce RFC 2.4 / RISK-07: clean, silent import in a fresh subprocess."""
    result = subprocess.run(
        [sys.executable, "-c", "import ed_client_core"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"Import failed: {result.stderr}"
    assert result.stdout == "", f"Unexpected stdout on import: {result.stdout!r}"
    assert result.stderr == "", f"Unexpected stderr on import: {result.stderr!r}"
