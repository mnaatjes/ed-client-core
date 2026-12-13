# `ed-client-core`

Core ingestion library for the *Elite Dangerous* telemetry client ecosystem.

## Status

**Phase:** Unified Process — **Inception** (Architecture & Specification Only; no implementation code yet).

## Responsibility

`ed-client-core` sits directly underneath specialized telemetry clients (`ed-state-client` and `ed-event-client`) as a thin, stateless ingestion package. It consolidates the three shared wire-to-domain pipeline stages so downstream clients never duplicate protocol parsing:

1. **Envelope Unwrapping:** Extracting nested JSON payloads (`"payload"`, `"payload_json"`, `"raw_payload"`) from `ed-telemetry` transport wrappers.
2. **Domain Hydration:** Translating raw JSON dictionaries and 64-bit cockpit bitmasks (`Flags`, `Flags2`) into strongly-typed `ed-models` dataclasses (`StatusTelemetry`, `JournalEvent`).
3. **Historical Frame Filtering:** Dropping stale frames where `timestamp < session_start` so reconnects never replay past events.

## Architecture & Governance

All internal design decisions, risks, and RFCs live strictly under [`architecture/`](architecture/README.md):

- **Governance Index:** [`architecture/README.md`](architecture/README.md)
- **Active RFC:** [`architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md`](architecture/rfcs/0001_flat_modular_core_ingestion_package_architecture.md)
- **Risk Register:** [`architecture/risk/risk-list.md`](architecture/risk/risk-list.md)
- **ADR Index:** [`architecture/adr/README.md`](architecture/adr/README.md)
