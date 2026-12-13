# `ed-client-core`

[![Version](https://img.shields.io/badge/version-v0.1.0-blue.svg)](CHANGELOG.md)

Core telemetry ingestion library for the *Elite Dangerous* client ecosystem (`ed-state-client` and `ed-event-client`).

## Responsibility

`ed-client-core` consolidates the three shared wire-to-domain ingestion stages underneath specialized clients so downstream packages never duplicate protocol parsing:

1. **Envelope Unwrapping (`envelope.py`):** Extracts nested JSON payloads (`"raw_payload"`, `"payload_json"`, `"payload"`) from `ed-telemetry` wrappers.
2. **Domain Hydration (`hydrator/`):** Translates raw JSON dictionaries and 64-bit status bitmasks into typed `ed-models` dataclasses (`StatusTelemetry`, `JournalEvent`).
3. **Historical Frame Filtering (`filters.py`):** Drops replayed frames where `timestamp < since_timestamp` using timezone-aware UTC normalization.

## Quickstart (Top-Level Facade)

### Consuming a Live Hydrated Stream

```python
from ed_client_core import HydratedStream, StreamConfig

config = StreamConfig(base_url="http://localhost:8080")
async with HydratedStream(config) as stream:
    async for item in stream:  # StatusTelemetry | JournalEvent
        print(item)
```

### Hydrating Single Payloads (REST State Seeding)

```python
from ed_client_core import hydrate_frame, hydrate_journal_event, hydrate_status, unwrap_envelope
```

## Verification

```bash
uv sync --extra dev
.venv/bin/python scripts/verify.py
```

## Architecture & Governance

All internal design decisions, risks, use-cases, and RFCs live strictly under [`architecture/`](architecture/README.md):

- **Governance Index:** [`architecture/README.md`](architecture/README.md)
- **ADRs:** [`architecture/adr/README.md`](architecture/adr/README.md)
- **Risk Register:** [`architecture/risk/risk-list.md`](architecture/risk/risk-list.md)
