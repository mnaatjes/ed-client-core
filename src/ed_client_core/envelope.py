"""Pure transport envelope unwrapping and frame timestamp extraction (RFC-0002 Stage 3)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

_WRAPPER_KEYS: tuple[str, ...] = ("raw_payload", "payload_json", "payload")


def _parse_json_object(raw_text: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        return None
    if isinstance(parsed, dict):
        return parsed
    return None


def unwrap_envelope(raw: Mapping[str, Any] | str) -> dict[str, Any] | None:
    """Extract the inner JSON dictionary from an ed-telemetry transport envelope.

    Checks wrapper keys in precedence order: ``raw_payload`` -> ``payload_json`` -> ``payload``.
    Returns ``None`` cleanly on malformed JSON or non-mapping payloads.
    """
    if isinstance(raw, str):
        return _parse_json_object(raw)

    for key in _WRAPPER_KEYS:
        if key not in raw:
            continue
        inner = raw[key]
        if isinstance(inner, str):
            return _parse_json_object(inner)
        if isinstance(inner, Mapping):
            return dict(inner)
        return None

    return dict(raw)


def extract_frame_timestamp(raw: Mapping[str, Any]) -> str | None:
    """Extract an ISO-8601 timestamp, preferring the inner game payload over outer arrival time."""
    unwrapped = unwrap_envelope(raw)
    if unwrapped is not None:
        inner_ts = unwrapped.get("timestamp")
        if isinstance(inner_ts, str) and inner_ts.strip():
            return inner_ts.strip()

    outer_ts = raw.get("timestamp")
    if isinstance(outer_ts, str) and outer_ts.strip():
        return outer_ts.strip()

    return None
