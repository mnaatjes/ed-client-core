"""Pure historical frame filtering with UTC datetime normalization (RFC-0002 Stage 5)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from ed_client_core.envelope import extract_frame_timestamp


def _parse_utc_datetime(raw_ts: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(raw_ts)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


class HistoricalFrameFilter:
    """Drops replayed telemetry frames whose timestamp predates ``since_timestamp``."""

    def __init__(
        self,
        since_timestamp: str | None = None,
        *,
        enabled: bool = True,
    ) -> None:
        self._enabled = enabled
        if since_timestamp is not None:
            parsed = _parse_utc_datetime(since_timestamp)
            if parsed is None:
                raise ValueError(f"Invalid ISO-8601 since_timestamp: {since_timestamp!r}")
            self._since_dt = parsed
        else:
            self._since_dt = datetime.now(UTC)

    @property
    def enabled(self) -> bool:
        """True when historical frame filtering is active."""
        return self._enabled

    @property
    def since_timestamp(self) -> str:
        """Normalized UTC ISO-8601 cutoff timestamp."""
        return self._since_dt.isoformat()

    def should_accept(self, frame: Mapping[str, Any]) -> bool:
        """Return False if filtering is enabled and frame timestamp predates cutoff."""
        if not self._enabled:
            return True

        raw_ts = extract_frame_timestamp(frame)
        if raw_ts is None:
            return True

        frame_dt = _parse_utc_datetime(raw_ts)
        if frame_dt is None:
            return True

        return frame_dt >= self._since_dt
