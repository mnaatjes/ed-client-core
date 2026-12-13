"""Smoke test verifying live network sockets are blocked in tests/unit/ (UC-03)."""

from __future__ import annotations

import socket

import pytest

from .conftest import NetworkAccessBlockedError


def test_offline_socket_guard_blocks_live_connections() -> None:
    """Verify UC-03 offline guard raises NetworkAccessBlockedError on live socket calls."""
    with pytest.raises(NetworkAccessBlockedError):
        socket.create_connection(("127.0.0.1", 8080), timeout=0.1)
