"""End-to-end UX and public contract tests for the Top-Level Facade (ADR-0004)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Mapping
from typing import Any

import pytest
from ed_models import JournalEvent, StatusTelemetry

import ed_client_core
from ed_client_core import (
    HistoricalFrameFilter,
    HydratedStream,
    RawFrameStreamProtocol,
    StreamConfig,
    __version__,
    hydrate_frame,
    hydrate_journal_event,
    hydrate_status,
    unwrap_envelope,
)

EXPECTED_PUBLIC_EXPORTS = {
    "FileDeltaEvent",
    "GameProcessEvent",
    "HistoricalFrameFilter",
    "HydratedStream",
    "RawFrameStreamProtocol",
    "StreamConfig",
    "StreamConnectedEvent",
    "TelemetryAuditEvent",
    "__version__",
    "hydrate_frame",
    "hydrate_journal_event",
    "hydrate_status",
    "unwrap_envelope",
}


class _FacadeFakeStream:
    async def open_stream(
        self,
        endpoint: str = "/api/v1/stream",
        topic: str | None = None,
    ) -> AsyncIterator[Mapping[str, Any]]:
        yield {"timestamp": "2026-12-13T12:01:00Z", "raw_payload": json.dumps({"Flags": 1})}
        yield {
            "timestamp": "2026-12-13T12:02:00Z",
            "payload": json.dumps(
                {
                    "timestamp": "2026-12-13T12:02:00Z",
                    "event": "Undocked",
                    "StationName": "Jameson Memorial",
                    "MarketID": 128666762,
                }
            ),
        }


def test_top_level_facade_exact_public_contract() -> None:
    """Verify ADR-0004: __all__ matches exact 9 curated symbols."""
    assert set(ed_client_core.__all__) == EXPECTED_PUBLIC_EXPORTS
    assert isinstance(__version__, str) and __version__


@pytest.mark.asyncio
async def test_top_level_facade_streaming_ux_recipe() -> None:
    """Verify downstream streaming UX using exclusively Top-Level Facade imports."""
    fake = _FacadeFakeStream()
    assert isinstance(fake, RawFrameStreamProtocol)

    cfg = StreamConfig(since_timestamp="2026-12-13T12:00:00Z")
    items: list[StatusTelemetry | JournalEvent] = []
    async with HydratedStream(cfg, raw_stream=fake) as stream:
        async for item in stream:
            items.append(item)

    assert len(items) == 2
    assert isinstance(items[0], StatusTelemetry)
    assert isinstance(items[1], JournalEvent)


def test_top_level_facade_single_payload_seeding_ux_recipe() -> None:
    """Verify REST seeding UX using exclusively Top-Level Facade primitives."""
    wrapped_status = {"raw_payload": json.dumps({"Flags": 16})}
    wrapped_journal = {
        "payload_json": json.dumps(
            {
                "timestamp": "2026-12-13T12:00:00Z",
                "event": "Undocked",
                "StationName": "Jameson Memorial",
                "MarketID": 128666762,
            }
        )
    }
    assert unwrap_envelope(wrapped_status) == {"Flags": 16}
    assert isinstance(hydrate_status(wrapped_status), StatusTelemetry)
    assert isinstance(hydrate_journal_event(wrapped_journal), JournalEvent)
    assert isinstance(hydrate_frame(wrapped_status), StatusTelemetry)
    assert HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00Z").enabled is True
