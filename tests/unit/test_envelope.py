"""Offline unit tests for Stage 3 envelope unwrapping (ADR-0003 / RISK-12)."""

from __future__ import annotations

import json

from ed_client_core.envelope import extract_frame_timestamp, unwrap_envelope


def test_unwrap_raw_payload_json_string() -> None:
    inner = {"Flags": 16, "LegalState": "Clean"}
    frame = {"topic": "status", "raw_payload": json.dumps(inner)}
    assert unwrap_envelope(frame) == inner


def test_unwrap_payload_json_string() -> None:
    inner = {"event": "FSDJump", "StarSystem": "Sol"}
    frame = {"topic": "journal", "payload_json": json.dumps(inner)}
    assert unwrap_envelope(frame) == inner


def test_unwrap_payload_string_and_dict() -> None:
    inner = {"event": "Docked", "StationName": "Jameson Memorial"}
    assert unwrap_envelope({"payload": json.dumps(inner)}) == inner
    assert unwrap_envelope({"payload": inner}) == inner


def test_unwrap_precedence_order() -> None:
    frame = {
        "raw_payload": json.dumps({"source": "raw_payload"}),
        "payload_json": json.dumps({"source": "payload_json"}),
        "payload": json.dumps({"source": "payload"}),
    }
    assert unwrap_envelope(frame) == {"source": "raw_payload"}


def test_unwrap_plain_dict_and_top_level_json_string() -> None:
    plain = {"event": "Undocked"}
    assert unwrap_envelope(plain) == plain
    assert unwrap_envelope(json.dumps(plain)) == plain


def test_unwrap_malformed_and_non_object_inputs_return_none() -> None:
    assert unwrap_envelope("{not valid json") is None
    assert unwrap_envelope("[1, 2, 3]") is None
    assert unwrap_envelope({"payload": "{bad json"}) is None
    assert unwrap_envelope({"payload": 12345}) is None


def test_extract_frame_timestamp_outer_and_nested() -> None:
    assert extract_frame_timestamp({"timestamp": "2026-12-13T12:00:00Z"}) == "2026-12-13T12:00:00Z"
    nested = {"payload": json.dumps({"event": "FSDJump", "timestamp": "2026-12-13T12:05:00Z"})}
    assert extract_frame_timestamp(nested) == "2026-12-13T12:05:00Z"
    assert extract_frame_timestamp({"event": "Music"}) is None
