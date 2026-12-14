"""Automated governance tests for acyclic internal imports & leaf purity (ADR-0001)."""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PKG_ROOT = REPO_ROOT / "src" / "ed_client_core"

PURE_LEAF_MODULES = {"control", "envelope", "filters", "hydrator"}
BANNED_LEAF_IMPORTS = {"aiohttp", "ed_transport", "httpx", "requests", "socket", "stream", "urllib"}


def _module_name_for_path(py_file: Path) -> str:
    rel = py_file.relative_to(PKG_ROOT.parent)
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _resolve_import_targets(py_file: Path, current_mod: str) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    targets: set[str] = set()
    is_pkg = py_file.name == "__init__.py"
    pkg_parts = current_mod.split(".") if is_pkg else current_mod.split(".")[:-1]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                targets.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                base = pkg_parts[: len(pkg_parts) - (node.level - 1)]
                if node.module:
                    targets.add(".".join([*base, node.module]))
                else:
                    for alias in node.names:
                        targets.add(".".join([*base, alias.name]))
            elif node.module:
                targets.add(node.module)
    return targets


def test_internal_import_graph_is_acyclic() -> None:
    """Enforce RFC 2.3 / RISK-02: zero circular imports across src/ed_client_core/."""
    py_files = sorted(PKG_ROOT.rglob("*.py"))
    mod_map = {_module_name_for_path(f): f for f in py_files}
    graph: dict[str, set[str]] = {mod: set() for mod in mod_map}

    for mod, py_file in mod_map.items():
        for target in _resolve_import_targets(py_file, mod):
            if target in mod_map and target != mod:
                graph[mod].add(target)

    visited: set[str] = set()
    in_stack: set[str] = set()

    def _dfs(node: str) -> None:
        visited.add(node)
        in_stack.add(node)
        for neighbor in graph[node]:
            assert neighbor not in in_stack, f"Circular import detected: {node} -> {neighbor}"
            if neighbor not in visited:
                _dfs(neighbor)
        in_stack.remove(node)

    for mod in graph:
        if mod not in visited:
            _dfs(mod)


ALLOWED_INTERNAL_IMPORTS: dict[str, set[str]] = {
    "envelope": set(),
    "protocols": set(),
    "control": {"envelope"},
    "filters": {"envelope"},
    "hydrator": {"envelope"},
    "stream": {"control", "envelope", "filters", "hydrator", "protocols"},
}


def test_pure_leaf_modules_have_no_network_or_stream_imports() -> None:
    """Enforce RFC 2.2: pure leaf modules never import stream or network/transport libraries."""
    for py_file in PKG_ROOT.rglob("*.py"):
        rel = py_file.relative_to(PKG_ROOT)
        top_stem = rel.parts[0].removesuffix(".py")
        if top_stem not in PURE_LEAF_MODULES:
            continue
        mod = _module_name_for_path(py_file)
        for target in _resolve_import_targets(py_file, mod):
            root_target = target.split(".")[0]
            last_target = target.split(".")[-1]
            assert root_target not in BANNED_LEAF_IMPORTS and last_target != "stream", (
                f"Pure leaf module {rel} must not import {target!r}"
            )


def test_strict_internal_layer_allowlist_and_transport_boundary() -> None:
    """Enforce ADR-0002: strict internal DAG allowlist and stream.py-only ed_transport."""
    for py_file in PKG_ROOT.rglob("*.py"):
        rel = py_file.relative_to(PKG_ROOT)
        if rel.parts == ("__init__.py",):
            continue
        top_stem = rel.parts[0].removesuffix(".py")
        mod = _module_name_for_path(py_file)
        allowed = ALLOWED_INTERNAL_IMPORTS.get(top_stem, set())

        for target in _resolve_import_targets(py_file, mod):
            root_target = target.split(".")[0]
            if root_target == "ed_transport":
                assert top_stem == "stream", (
                    f"Only stream.py may import ed_transport (found in {rel})"
                )
            if target.startswith("ed_client_core."):
                target_top = target.split(".")[1]
                if target_top != top_stem:
                    assert target_top in allowed, (
                        f"Disallowed internal import {top_stem} -> {target_top} in {rel} "
                        f"(allowed: {sorted(allowed)})"
                    )
