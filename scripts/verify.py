"""Unified local and CI quality gate runner for ed-client-core (ADR-0001)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_gate(label: str, command: list[str]) -> None:
    print(f"\n[RUNNING] {label}...")
    result = subprocess.run(command, cwd=REPO_ROOT, check=False)
    if result.returncode != 0:
        print(f"[FAILED] {label} (exit code {result.returncode})")
        sys.exit(result.returncode)
    print(f"[PASSED] {label}")


def main() -> None:
    """Execute all automated governance, typing, and test gates sequentially."""
    python_bin = sys.executable
    gates: list[tuple[str, list[str]]] = [
        ("uv lock check", ["uv", "lock", "--check"]),
        ("Ruff lint check", [python_bin, "-m", "ruff", "check", "."]),
        ("Ruff format check", [python_bin, "-m", "ruff", "format", "--check", "."]),
        ("MyPy strict type check", [python_bin, "-m", "mypy", "src", "scripts", "tests"]),
        (
            "Pytest architecture governance suite",
            [python_bin, "-m", "pytest", "tests/architecture"],
        ),
        ("Pytest offline unit suite", [python_bin, "-m", "pytest", "tests/unit"]),
    ]

    for label, command in gates:
        _run_gate(label, command)

    print("\nAll ADR-0001 Quality Gates Passed.")


if __name__ == "__main__":
    main()
