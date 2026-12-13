"""Offline unit tests for Status-vs-Journal hydration routing (ADR-0003 / RISK-15)."""

from __future__ import annotations

import json

from ed_models import JournalEvent, StatusTelemetry

from ed_client_core.hydrator import hydrate_frame


def test_router_routes_status_event_with_flags_to_status_telemetry() -> None:
    """Verify RISK-15: payload with both event='Status' and Flags routes to StatusTelemetry."""
    payload = {"timestamp": "2026-12-13T12:00:00Z", "event": "Status", "Flags": 16}
    result = hydrate_frame({"raw_payload": json.dumps(payload)})
    assert isinstance(result, StatusTelemetry)


def test_router_routes_flags_only_to_status_telemetry() -> None:
    result = hydrate_frame({"Flags": 1, "Pips": [4, 4, 4]})
    assert isinstance(result, StatusTelemetry)


def test_router_routes_journal_event_to_journal_model() -> None:
    payload = {
        "timestamp": "2026-12-13T12:01:00Z",
        "event": "Undocked",
        "StationName": "Jameson Memorial",
        "MarketID": 128666762,
    }
    result = hydrate_frame({"payload": json.dumps(payload)})
    assert isinstance(result, JournalEvent)
    assert result.event == "Undocked"


def test_router_returns_none_for_unrecognized_or_malformed() -> None:
    assert hydrate_frame({}) is None
    assert hydrate_frame({"foo": "bar"}) is None
    assert hydrate_frame("{bad json") is None
