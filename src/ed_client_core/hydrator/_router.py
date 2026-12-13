"""Private frame hydration router distinguishing Status vs. Journal payloads (RISK-15)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ed_models import JournalEvent, StatusTelemetry

from ed_client_core.envelope import unwrap_envelope

from ._journal import hydrate_journal_event
from ._status import hydrate_status


def hydrate_frame(raw: Mapping[str, Any] | str) -> StatusTelemetry | JournalEvent | None:
    """Route an unwrapped telemetry frame to StatusTelemetry or JournalEvent hydration."""
    data = unwrap_envelope(raw)
    if data is None:
        return None

    event_name = data.get("event")
    if isinstance(event_name, str) and event_name.strip():
        if event_name.strip() == "Status":
            return hydrate_status(data)
        return hydrate_journal_event(data)

    if "Flags" in data:
        return hydrate_status(data)

    return None
