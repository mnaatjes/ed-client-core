"""Offline unit tests for Frontier Journal event hydration (ADR-0003 / UC-06)."""

from __future__ import annotations

import json

from ed_models import JournalEvent

from ed_client_core.hydrator import hydrate_journal_event


def test_hydrate_known_journal_event_from_wrapped_envelope() -> None:
    payload = {
        "timestamp": "2026-12-13T12:00:00Z",
        "event": "FSDJump",
        "StarSystem": "Sol",
        "SystemAddress": 10477373803,
        "StarPos": [0.0, 0.0, 0.0],
        "JumpDist": 10.5,
        "FuelUsed": 1.2,
        "FuelLevel": 30.8,
    }
    wrapped = {"topic": "journal", "payload_json": json.dumps(payload)}
    event = hydrate_journal_event(wrapped)
    assert isinstance(event, JournalEvent)
    assert event.event == "FSDJump"


def test_hydrate_journal_event_missing_key_or_malformed_returns_none() -> None:
    assert hydrate_journal_event({"StarSystem": "Sol"}) is None
    assert hydrate_journal_event({"event": ""}) is None
    assert hydrate_journal_event("{corrupt") is None
    assert hydrate_journal_event({"payload": "{corrupt"}) is None
