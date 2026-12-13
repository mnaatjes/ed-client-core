"""Private Frontier Journal event hydrator (RFC-0002 Stage 4)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ed_models import JournalEvent, parse_journal_event

from ed_client_core.envelope import unwrap_envelope


def hydrate_journal_event(raw: Mapping[str, Any] | str) -> JournalEvent | None:
    """Hydrate a raw or wrapped Frontier Journal payload into ``ed_models.JournalEvent``."""
    data = unwrap_envelope(raw)
    if data is None:
        return None

    event_name = data.get("event")
    if not isinstance(event_name, str) or not event_name.strip():
        return None

    try:
        parsed: JournalEvent | None = parse_journal_event(data)
    except Exception:
        return None
    return parsed
