"""Offline unit tests for Status.json hydration (ADR-0003 / UC-06)."""

from __future__ import annotations

import json

from ed_models import StatusFlags, StatusFlags2, StatusTelemetry

from ed_client_core.hydrator import hydrate_status


def test_hydrate_full_status_payload() -> None:
    raw = {
        "Flags": int(StatusFlags.DOCKED | StatusFlags.LANDING_GEAR_DOWN),
        "Flags2": int(StatusFlags2.ON_FOOT),
        "Pips": [2, 8, 2],
        "Fuel": {"FuelMain": 32.5, "FuelReservoir": 0.63},
        "Cargo": 12,
        "LegalState": "Speeding",
        "Latitude": 12.34,
        "Longitude": -56.78,
        "Altitude": 150.0,
        "Heading": 270.0,
        "PlanetRadius": 2400000.0,
        "BodyName": "Shinrarta Dezhra AB 2",
        "Destination": {"System": 3932277478106, "Body": 0, "Name": "Jameson Memorial"},
    }
    result = hydrate_status(raw)
    assert isinstance(result, StatusTelemetry)
    assert StatusFlags.DOCKED in result.flags
    assert StatusFlags.LANDING_GEAR_DOWN in result.flags
    assert StatusFlags2.ON_FOOT in result.flags2
    assert result.pips == (2, 8, 2)
    assert result.fuel_main == 32.5
    assert result.fuel_reservoir == 0.63
    assert result.cargo == 12
    assert result.legal_state == "Speeding"
    assert result.latitude == 12.34
    assert result.longitude == -56.78
    assert result.altitude == 150.0
    assert result.heading == 270.0
    assert result.planet_radius == 2400000.0
    assert result.body_name == "Shinrarta Dezhra AB 2"
    assert result.additional_fields["Destination"]["Name"] == "Jameson Memorial"


def test_hydrate_minimal_status_defaults() -> None:
    result = hydrate_status({"Flags": 0})
    assert isinstance(result, StatusTelemetry)
    assert result.pips == (4, 4, 4)
    assert result.fuel_main == 0.0
    assert result.fuel_reservoir == 0.0
    assert result.cargo == 0
    assert result.legal_state == "Clean"
    assert result.latitude is None


def test_hydrate_status_wrapped_envelope_and_malformed() -> None:
    wrapped = {"raw_payload": json.dumps({"Flags": 1, "Pips": [4, 4, 4]})}
    result = hydrate_status(wrapped)
    assert isinstance(result, StatusTelemetry)
    assert hydrate_status("{bad json") is None
    assert hydrate_status({"Flags": "not-an-int"}) is None
