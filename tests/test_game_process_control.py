"""Unit tests for GameProcessEvent control-plane hydration and REST status querying (ADR-0006)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import pytest

from ed_client_core import GameProcessEvent, HydratedStream, StreamConfig
from ed_client_core.control import hydrate_control_frame


class _FakeRawStream:
    """In-memory raw frame stream implementing RawFrameStreamProtocol."""

    def __init__(self, frames: list[dict[str, Any]]) -> None:
        self._frames = frames

    async def open_stream(
        self,
        endpoint: str = "/api/v1/stream",
        topic: str | None = None,
    ) -> AsyncIterator[Any]:
        for frame in self._frames:
            yield frame


@dataclass(frozen=True)
class _FakeHttpResponse:
    is_success: bool
    text: str


class _FakeTransportClient:
    """Minimal async transport stub supporting get_async and aclose."""

    def __init__(self, response: _FakeHttpResponse) -> None:
        self._response = response
        self.requested_urls: list[str] = []

    async def get_async(self, url: str, **kwargs: Any) -> _FakeHttpResponse:
        self.requested_urls.append(url)
        return self._response

    async def aclose(self) -> None:
        return None


def test_hydrate_control_frame_parses_telemetry_lifecycle() -> None:
    """Valid telemetry.lifecycle SSE envelope hydrates into GameProcessEvent."""
    inner = {
        "event": "GameProcessStateChanged",
        "timestamp": "2026-12-17T01:28:01+00:00",
        "state": "STOPPED_CRASH_OR_KILL",
        "previous_state": "RUNNING_ACTIVE",
        "is_running": False,
        "pid": None,
        "process_name": None,
        "started_at_utc": None,
        "last_telemetry_at_utc": "2026-12-17T01:26:36+00:00",
        "exit_reason": "crash_or_force_kill",
    }
    envelope = {
        "topic": "telemetry.lifecycle",
        "timestamp": "2026-12-17T01:28:01+00:00",
        "payload": json.dumps(inner),
    }

    result = hydrate_control_frame(envelope)
    assert isinstance(result, GameProcessEvent)
    assert result.state == "STOPPED_CRASH_OR_KILL"
    assert result.previous_state == "RUNNING_ACTIVE"
    assert result.is_running is False
    assert result.pid is None
    assert result.exit_reason == "crash_or_force_kill"
    assert result.last_telemetry_at_utc == "2026-12-17T01:26:36+00:00"
    assert result.timestamp == "2026-12-17T01:28:01+00:00"


def test_hydrate_control_frame_rejects_malformed_lifecycle_payload() -> None:
    """Malformed or incomplete telemetry.lifecycle payloads return None."""
    assert hydrate_control_frame({"topic": "telemetry.lifecycle", "payload": "{bad json"}) is None
    assert (
        hydrate_control_frame(
            {"topic": "telemetry.lifecycle", "payload": json.dumps({"state": "STOPPED"})}
        )
        is None
    )


@pytest.mark.asyncio
async def test_hydrated_stream_yields_game_process_event_and_skips_malformed() -> None:
    """HydratedStream yields valid GameProcessEvent frames and skips malformed lifecycle frames."""
    valid_frame = {
        "topic": "telemetry.lifecycle",
        "timestamp": "2026-12-17T01:22:06+00:00",
        "payload": json.dumps(
            {
                "event": "GameProcessStateChanged",
                "state": "RUNNING_ACTIVE",
                "previous_state": "STOPPED_CLEAN",
                "is_running": True,
                "pid": 18650,
                "process_name": "EliteDangerous64.exe",
                "started_at_utc": "2026-12-17T01:22:06+00:00",
                "last_telemetry_at_utc": "2026-12-17T01:21:20+00:00",
                "exit_reason": None,
            }
        ),
    }
    malformed_frame = {
        "topic": "telemetry.lifecycle",
        "timestamp": "2026-12-17T01:22:07+00:00",
        "payload": "not-valid-json",
    }

    stream = HydratedStream(
        config=StreamConfig(filter_historical=True),
        raw_stream=_FakeRawStream([valid_frame, malformed_frame]),
    )
    items = [item async for item in stream]

    assert len(items) == 1
    assert isinstance(items[0], GameProcessEvent)
    assert items[0].state == "RUNNING_ACTIVE"
    assert items[0].is_running is True
    assert items[0].pid == 18650
    assert items[0].process_name == "EliteDangerous64.exe"


@pytest.mark.asyncio
async def test_get_game_process_status_hydrates_rest_snapshot(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HydratedStream.get_game_process_status() hydrates 200 OK JSON and returns None on 503."""
    ok_body = json.dumps(
        {
            "state": "RUNNING_ACTIVE",
            "is_running": True,
            "pid": 20119,
            "process_name": "EliteDangerous64.exe",
            "started_at_utc": "2026-12-17T01:33:02+00:00",
            "last_telemetry_at_utc": "2026-12-17T01:36:25+00:00",
            "exit_reason": None,
        }
    )
    fake_client = _FakeTransportClient(_FakeHttpResponse(is_success=True, text=ok_body))
    monkeypatch.setattr(
        "ed_client_core.stream.create_async_transport_client",
        lambda **kwargs: fake_client,
    )
    stream = HydratedStream(config=StreamConfig(base_url="http://michael-desktop:8080"))

    status = await stream.get_game_process_status()
    assert fake_client.requested_urls == ["http://michael-desktop:8080/api/v1/system/game-process"]
    assert isinstance(status, GameProcessEvent)
    assert status.state == "RUNNING_ACTIVE"
    assert status.is_running is True
    assert status.pid == 20119
    await stream.aclose()

    # Non-success (e.g., 503 Service Unavailable) returns None cleanly
    err_client = _FakeTransportClient(_FakeHttpResponse(is_success=False, text=""))
    monkeypatch.setattr(
        "ed_client_core.stream.create_async_transport_client",
        lambda **kwargs: err_client,
    )
    stream2 = HydratedStream(config=StreamConfig(base_url="http://michael-desktop:8080"))
    assert await stream2.get_game_process_status() is None
    await stream2.aclose()
