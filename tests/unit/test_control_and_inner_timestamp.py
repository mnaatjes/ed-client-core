"""Offline unit tests for ADR-0005 control-plane DTOs and inner-first timestamp filtering."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Mapping
from typing import Any

import pytest
from ed_models import JournalEvent

from ed_client_core import (
    FileDeltaEvent,
    HydratedStream,
    StreamConfig,
    StreamConnectedEvent,
    TelemetryAuditEvent,
)
from ed_client_core.envelope import extract_frame_timestamp


class _FakeRawStream:
    def __init__(self, frames: list[Mapping[str, Any]]) -> None:
        self._frames = frames

    async def open_stream(
        self,
        endpoint: str = "/api/v1/stream",
        topic: str | None = None,
    ) -> AsyncIterator[Mapping[str, Any]]:
        _ = (endpoint, topic)
        for frame in self._frames:
            yield frame


def test_extract_frame_timestamp_prefers_inner_game_timestamp_over_outer() -> None:
    wrapped = {
        "topic": "telemetry.journal",
        "timestamp": "2026-12-14T00:00:59Z",
        "payload": json.dumps({"timestamp": "2026-12-13T23:58:15Z", "event": "LoadGame"}),
    }
    assert extract_frame_timestamp(wrapped) == "2026-12-13T23:58:15Z"

    outer_only = {
        "topic": "telemetry.journal",
        "timestamp": "2026-12-14T00:00:59Z",
        "payload": json.dumps({"event": "LoadGame"}),
    }
    assert extract_frame_timestamp(outer_only) == "2026-12-14T00:00:59Z"


@pytest.mark.asyncio
async def test_hydrated_stream_routes_control_frames_and_filters_historical_burst() -> None:
    frames: list[Mapping[str, Any]] = [
        {"event": "connected"},
        {
            "topic": "telemetry.file_delta",
            "target": "Status.json",
            "action": "modified",
            "raw_hash": "abc123",
            "timestamp": "2026-12-14T00:01:00Z",
        },
        {
            "topic": "telemetry.audit",
            "timestamp": "2026-12-14T00:01:01Z",
            "payload": json.dumps(
                {
                    "timestamp": "2026-12-14T00:01:01Z",
                    "action": "line_quarantined",
                    "target_path": "/tmp/Journal.log",
                    "detail": "Orphaned fragment",
                }
            ),
        },
        # Historical replay event wrapped with fresh outer server timestamp -> MUST be dropped
        {
            "topic": "telemetry.journal",
            "timestamp": "2026-12-14T00:01:02Z",
            "payload": json.dumps(
                {
                    "timestamp": "2026-12-13T23:58:00Z",
                    "event": "Music",
                    "MusicTrack": "Exploration",
                }
            ),
        },
        # Live game event -> MUST pass
        {
            "topic": "telemetry.journal",
            "timestamp": "2026-12-14T00:01:05Z",
            "payload": json.dumps(
                {
                    "timestamp": "2026-12-14T00:01:05Z",
                    "event": "Music",
                    "MusicTrack": "NoTrack",
                }
            ),
        },
    ]

    config = StreamConfig(
        filter_historical=True,
        since_timestamp="2026-12-14T00:01:00Z",
    )
    stream = HydratedStream(config=config, raw_stream=_FakeRawStream(frames))

    items = [item async for item in stream]
    assert len(items) == 4
    assert isinstance(items[0], StreamConnectedEvent)
    assert not isinstance(items[0], JournalEvent)
    assert isinstance(items[1], FileDeltaEvent)
    assert items[1].target == "Status.json"
    assert isinstance(items[2], TelemetryAuditEvent)
    assert items[2].action == "line_quarantined"
    assert isinstance(items[3], JournalEvent)
    assert getattr(items[3], "MusicTrack", None) == "NoTrack"
