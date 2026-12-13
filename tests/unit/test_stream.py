"""Offline unit tests for HydratedStream & RawFrameStreamProtocol (ADR-0003 / UC-03 / UC-05)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Mapping
from typing import Any

import pytest
from ed_models import JournalEvent, StatusTelemetry
from ed_transport import RawStreamEventDTO

from ed_client_core.protocols import RawFrameStreamProtocol
from ed_client_core.stream import HydratedStream, StreamConfig


class FakeRawFrameStream:
    """In-memory fake satisfying PEP 544 RawFrameStreamProtocol (zero network I/O)."""

    def __init__(self, frames: list[Any]) -> None:
        self._frames = frames
        self.requested_endpoints: list[tuple[str, str | None]] = []

    async def open_stream(
        self,
        endpoint: str = "/api/v1/stream",
        topic: str | None = None,
    ) -> AsyncIterator[Mapping[str, Any] | Any]:
        self.requested_endpoints.append((endpoint, topic))
        for frame in self._frames:
            yield frame


@pytest.mark.asyncio
async def test_hydrated_stream_yields_status_and_journal_and_filters_history() -> None:
    fake = FakeRawFrameStream(
        [
            # Historical frame -> dropped
            {
                "timestamp": "2026-12-13T11:00:00Z",
                "payload_json": json.dumps(
                    {
                        "timestamp": "2026-12-13T11:00:00Z",
                        "event": "Undocked",
                        "StationName": "Old Station",
                        "MarketID": 1,
                    }
                ),
            },
            # Malformed frame -> logged and skipped (RISK-13)
            "{corrupt json frame",
            # Live Status frame wrapped in RawStreamEventDTO -> yielded
            RawStreamEventDTO(
                event_type="status",
                data=json.dumps({"timestamp": "2026-12-13T12:01:00Z", "Flags": 16}),
            ),
            # Live Journal frame -> yielded
            {
                "timestamp": "2026-12-13T12:02:00Z",
                "payload": json.dumps(
                    {
                        "timestamp": "2026-12-13T12:02:00Z",
                        "event": "Undocked",
                        "StationName": "Jameson Memorial",
                        "MarketID": 128666762,
                    }
                ),
            },
        ]
    )
    assert isinstance(fake, RawFrameStreamProtocol)

    config = StreamConfig(
        base_url="http://localhost:8080",
        since_timestamp="2026-12-13T12:00:00Z",
        filter_historical=True,
    )
    received: list[StatusTelemetry | JournalEvent] = []
    async with HydratedStream(config, raw_stream=fake) as stream:
        async for item in stream:
            received.append(item)

    assert len(received) == 2
    assert isinstance(received[0], StatusTelemetry)
    assert isinstance(received[1], JournalEvent)
    assert received[1].event == "Undocked"
    assert fake.requested_endpoints == [("/api/v1/stream", None)]


@pytest.mark.asyncio
async def test_hydrated_stream_replay_mode_keeps_historical_frames() -> None:
    fake = FakeRawFrameStream(
        [
            {
                "timestamp": "2020-01-01T00:00:00Z",
                "payload": json.dumps({"Flags": 1}),
            }
        ]
    )
    config = StreamConfig(
        since_timestamp="2026-12-13T12:00:00Z",
        filter_historical=False,
    )
    items = [item async for item in HydratedStream(config, raw_stream=fake)]
    assert len(items) == 1
    assert isinstance(items[0], StatusTelemetry)


@pytest.mark.asyncio
async def test_hydrated_stream_forwards_api_key_as_default_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[dict[str, str] | None] = []

    class _DummyTransport:
        async def aclose(self) -> None:
            return None

    def _fake_factory(*, default_headers: dict[str, str] | None = None) -> _DummyTransport:
        captured.append(default_headers)
        return _DummyTransport()

    monkeypatch.setattr("ed_client_core.stream.create_async_transport_client", _fake_factory)

    async with HydratedStream(StreamConfig(api_key="top-secret")):
        pass
    async with HydratedStream(StreamConfig(api_key=None)):
        pass

    assert captured == [
        {"X-API-Key": "top-secret", "Authorization": "Bearer top-secret"},
        None,
    ]
