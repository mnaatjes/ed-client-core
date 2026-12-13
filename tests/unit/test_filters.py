"""Offline unit tests for HistoricalFrameFilter (ADR-0003 / RISK-14 / UC-07)."""

from __future__ import annotations

import json

import pytest

from ed_client_core.filters import HistoricalFrameFilter


def test_filter_drops_older_and_accepts_equal_or_newer() -> None:
    flt = HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00Z")
    assert flt.should_accept({"timestamp": "2026-12-13T11:59:59Z"}) is False
    assert flt.should_accept({"timestamp": "2026-12-13T12:00:00Z"}) is True
    assert flt.should_accept({"timestamp": "2026-12-13T12:00:01Z"}) is True


def test_filter_normalizes_mixed_iso8601_offsets() -> None:
    """Verify RISK-14: mixed Z vs +00:00 and non-UTC offsets compare accurately."""
    flt = HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00+00:00")
    assert flt.should_accept({"timestamp": "2026-12-13T12:00:00Z"}) is True
    # 13:00+02:00 is 11:00 UTC -> older than 12:00 UTC
    assert flt.should_accept({"timestamp": "2026-12-13T13:00:00+02:00"}) is False
    # 08:00-05:00 is 13:00 UTC -> newer than 12:00 UTC
    assert flt.should_accept({"timestamp": "2026-12-13T08:00:00-05:00"}) is True


def test_filter_disabled_accepts_all_frames() -> None:
    flt = HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00Z", enabled=False)
    assert flt.enabled is False
    assert flt.should_accept({"timestamp": "2020-01-01T00:00:00Z"}) is True


def test_filter_missing_or_malformed_timestamp_fails_open() -> None:
    flt = HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00Z")
    assert flt.should_accept({"event": "Music"}) is True
    assert flt.should_accept({"timestamp": "not-a-timestamp"}) is True


def test_filter_extracts_timestamp_from_nested_payload() -> None:
    flt = HistoricalFrameFilter(since_timestamp="2026-12-13T12:00:00Z")
    old_nested = {"payload": json.dumps({"event": "Docked", "timestamp": "2026-12-13T11:00:00Z"})}
    new_nested = {"payload": json.dumps({"event": "Docked", "timestamp": "2026-12-13T12:30:00Z"})}
    assert flt.should_accept(old_nested) is False
    assert flt.should_accept(new_nested) is True


def test_filter_rejects_invalid_since_timestamp() -> None:
    with pytest.raises(ValueError, match="Invalid ISO-8601"):
        HistoricalFrameFilter(since_timestamp="garbage")
