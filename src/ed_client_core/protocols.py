"""PEP 544 Protocol seams for dependency injection and offline unit testing (UC-03)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class RawFrameStreamProtocol(Protocol):
    """Structural contract for any async telemetry frame stream source."""

    def open_stream(
        self,
        endpoint: str = "/api/v1/stream",
        topic: str | None = None,
    ) -> AsyncIterator[Mapping[str, Any] | Any]:
        """Open a persistent stream yielding raw telemetry frames or stream DTOs."""
        ...
