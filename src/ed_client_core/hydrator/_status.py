"""Private Status.json bitmask and telemetry hydrator (RFC-0002 Stage 4)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ed_models import StatusFlags, StatusFlags2, StatusTelemetry

from ed_client_core.envelope import unwrap_envelope


def _optional_float(data: Mapping[str, Any], key: str) -> float | None:
    val = data.get(key)
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _optional_str(data: Mapping[str, Any], key: str) -> str | None:
    val = data.get(key)
    if val is None:
        return None
    return str(val)


def hydrate_status(raw: Mapping[str, Any] | str) -> StatusTelemetry | None:
    """Hydrate a raw or wrapped Status.json payload into ``ed_models.StatusTelemetry``."""
    data = unwrap_envelope(raw)
    if data is None:
        return None

    try:
        flags = int(data.get("Flags", 0))
        flags2 = int(data.get("Flags2", 0))
        cargo = int(data.get("Cargo", 0))
    except (TypeError, ValueError):
        return None

    raw_pips = data.get("Pips", [4, 4, 4])
    if isinstance(raw_pips, list) and len(raw_pips) >= 3:
        try:
            pips = (int(raw_pips[0]), int(raw_pips[1]), int(raw_pips[2]))
        except (TypeError, ValueError):
            pips = (4, 4, 4)
    else:
        pips = (4, 4, 4)

    fuel = data.get("Fuel")
    if isinstance(fuel, Mapping):
        fuel_main = _optional_float(fuel, "FuelMain") or 0.0
        fuel_reservoir = _optional_float(fuel, "FuelReservoir") or 0.0
    else:
        fuel_main = 0.0
        fuel_reservoir = 0.0

    legal_state = str(data.get("LegalState", "Clean"))

    additional: dict[str, Any] = {}
    destination = data.get("Destination")
    if isinstance(destination, Mapping):
        additional["Destination"] = dict(destination)

    return StatusTelemetry(
        flags=StatusFlags(flags),
        flags2=StatusFlags2(flags2),
        pips=pips,
        fuel_main=fuel_main,
        fuel_reservoir=fuel_reservoir,
        cargo=cargo,
        legal_state=legal_state,
        latitude=_optional_float(data, "Latitude"),
        longitude=_optional_float(data, "Longitude"),
        altitude=_optional_float(data, "Altitude"),
        heading=_optional_float(data, "Heading"),
        planet_radius=_optional_float(data, "PlanetRadius"),
        body_name=_optional_str(data, "BodyName"),
        additional_fields=additional,
    )
