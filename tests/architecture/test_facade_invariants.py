"""Standardized facade compliance tests (FAC-01, FAC-09, FAC-10)."""

from __future__ import annotations

from pathlib import Path

import ed_client_core


def test_facade_invariants_fac01_fac09_fac10() -> None:
    """FAC-01, FAC-09, FAC-10: __all__ sorted, __version__ exported, .importlinter present."""
    assert "__version__" in ed_client_core.__all__
    assert list(ed_client_core.__all__) == sorted(ed_client_core.__all__)
    repo_root = Path(__file__).resolve().parents[2]
    assert (repo_root / ".importlinter").exists()
    cli_health = Path(ed_client_core.__file__).parent / "adapters" / "driving" / "cli_health.py"
    assert not cli_health.exists()
