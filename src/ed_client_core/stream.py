"""Hydrated async telemetry stream orchestrator (RFC-0002 / PEP 525)."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from typing import Any, cast

from ed_models import JournalEvent, StatusTelemetry
from ed_transport import AsyncTransportClient, create_async_transport_client

from ed_client_core.control import (
    ControlFrame,
    GameProcessEvent,
    hydrate_control_frame,
    hydrate_game_process_payload,
)
from ed_client_core.envelope import unwrap_envelope
from ed_client_core.filters import HistoricalFrameFilter
from ed_client_core.hydrator import hydrate_frame
from ed_client_core.protocols import RawFrameStreamProtocol

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StreamConfig:
    """Immutable configuration for opening a hydrated telemetry stream."""

    base_url: str = "http://localhost:8080"
    endpoint: str = "/api/v1/stream"
    topic: str | None = None
    filter_historical: bool = True
    since_timestamp: str | None = None
    api_key: str | None = None

    def build_stream_url(self) -> str:
        """Combine ``base_url`` and ``endpoint`` cleanly without duplicate slashes."""
        return f"{self.base_url.rstrip('/')}/{self.endpoint.lstrip('/')}"


def _coerce_frame_mapping(raw_item: Any) -> Mapping[str, Any] | None:
    if isinstance(raw_item, Mapping):
        return raw_item
    if isinstance(raw_item, str):
        return unwrap_envelope(raw_item)
    data_attr = getattr(raw_item, "data", None)
    if isinstance(data_attr, str):
        return unwrap_envelope(data_attr)
    if isinstance(data_attr, Mapping):
        return data_attr
    return None


class HydratedStream:
    """Stateless PEP 525 async iterator yielding hydrated ``StatusTelemetry | JournalEvent``."""

    def __init__(
        self,
        config: StreamConfig | None = None,
        *,
        raw_stream: RawFrameStreamProtocol | None = None,
    ) -> None:
        self._config = config or StreamConfig()
        self._injected_stream = raw_stream
        self._owned_client: AsyncTransportClient | None = None
        self._filter = HistoricalFrameFilter(
            since_timestamp=self._config.since_timestamp,
            enabled=self._config.filter_historical,
        )

    @property
    def config(self) -> StreamConfig:
        """Immutable stream configuration."""
        return self._config

    def _build_default_headers(self) -> dict[str, str] | None:
        if not self._config.api_key:
            return None
        return {
            "X-API-Key": self._config.api_key,
            "Authorization": f"Bearer {self._config.api_key}",
        }

    async def __aenter__(self) -> HydratedStream:
        if self._injected_stream is None and self._owned_client is None:
            self._owned_client = create_async_transport_client(
                default_headers=self._build_default_headers()
            )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Release any internally owned ``ed-transport`` client resources."""
        if self._owned_client is not None:
            await self._owned_client.aclose()
            self._owned_client = None

    def _active_source(self) -> RawFrameStreamProtocol:
        if self._injected_stream is not None:
            return self._injected_stream
        if self._owned_client is None:
            self._owned_client = create_async_transport_client(
                default_headers=self._build_default_headers()
            )
        return cast(RawFrameStreamProtocol, self._owned_client)

    async def get_game_process_status(
        self,
        *,
        endpoint: str = "/api/v1/system/game-process",
    ) -> GameProcessEvent | None:
        """Query the current host game process lifecycle state from ed-telemetry REST API."""
        client = self._owned_client
        if client is None:
            client = create_async_transport_client(default_headers=self._build_default_headers())
            self._owned_client = client
        url = f"{self._config.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        try:
            response = await client.get_async(url)
        except Exception:
            _logger.exception("Failed to query game process status from %s", url)
            return None
        if not response.is_success:
            _logger.debug("Game process status endpoint returned non-success for %s", url)
            return None
        parsed = unwrap_envelope(response.text)
        if parsed is None:
            return None
        return hydrate_game_process_payload(parsed)

    async def __aiter__(
        self,
    ) -> AsyncIterator[StatusTelemetry | JournalEvent | ControlFrame]:
        source = self._active_source()
        endpoint = (
            self._config.endpoint
            if self._injected_stream is not None
            else self._config.build_stream_url()
        )
        async for raw_item in source.open_stream(endpoint=endpoint, topic=self._config.topic):
            try:
                frame = _coerce_frame_mapping(raw_item)
                if frame is None:
                    _logger.warning("Skipping unparseable raw stream frame: %r", raw_item)
                    continue
                control = hydrate_control_frame(frame)
                if control is not None:
                    yield control
                    continue
                if frame.get("topic") in {
                    "telemetry.audit",
                    "telemetry.file_delta",
                    "telemetry.lifecycle",
                }:
                    _logger.debug(
                        "Skipping malformed control frame on topic=%s",
                        frame.get("topic"),
                    )
                    continue
                if not self._filter.should_accept(frame):
                    continue
                hydrated = hydrate_frame(frame)
                if hydrated is None:
                    _logger.debug("Skipping non-hydratable telemetry frame")
                    continue
                yield hydrated
            except Exception:
                _logger.exception("Failed to process inbound telemetry frame; skipping")
                continue
