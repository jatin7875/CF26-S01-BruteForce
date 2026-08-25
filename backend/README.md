# CityPulse Phase 4 Intelligent Event Fabric

Phase 4 extends the real-time fabric with deterministic city-operations intelligence:

```text
Simulator → FastAPI → Kafka → normalization → Redis SETNX deduplication
          → Haversine/event-time correlation → incident + severity rules
          → routing + delivery/recovery → PostgreSQL provenance
          → /ws/events → React
```

`POST /api/events` validates schema versions 1 and 2, waits for Kafka acknowledgement, and returns `202 Accepted`. It never writes the event directly. The consumer is the single intelligent persistence path and manually commits offset `N + 1` only after the database transaction completes. Duplicate publications are intentionally accepted so Redis and PostgreSQL can suppress all duplicate incident, severity, routing, and delivery side effects while retaining an audit observation.

## Prerequisites

- Python 3.12+
- Node.js 22+
- Docker Desktop
- Ports `3000`, `6379`, `8000`, `9092`, and `55432` available

## First-time setup on Windows

```powershell
cd backend
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d postgres kafka redis
alembic upgrade head
python -m app.db.seed
python scripts/create_topics.py
```

Change the example database password, JWT secret, and simulator API key in `.env`. Keep `DATABASE_URL` and `POSTGRES_PASSWORD` consistent. Local `.env` files are ignored by Git.

The topic initializer is idempotent. It creates:

| Topic | Partitions | Replication |
| --- | ---: | ---: |
| `city-events` | 3 | 1 |
| `city-events-dead-letter` | 1 | 1 |

## Start the system

Start dependencies and the API:

```powershell
cd backend
docker compose up -d postgres kafka redis
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python scripts/create_topics.py
uvicorn app.main:app --reload --port 8000
```

The default `KAFKA_EMBEDDED_CONSUMER=true` runs the consumer as an application background task. This is the recommended local mode because it can broadcast through the API process's in-memory WebSocket connection manager. For consumer-only diagnostics, set the embedded consumer to `false` and run `python -m app.kafka.consumer`; a separate-process consumer would need a shared broadcast backplane before it can update API WebSocket clients.

Start the frontend from the project root:

```powershell
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open:

- UI: `http://localhost:3000`
- OpenAPI: `http://localhost:8000/docs`
- Health: `http://localhost:8000/api/health`
- WebSocket: `ws://localhost:8000/ws/events`

## Simulators

Every simulator shares `base_simulator.py`, the schema-v1 event contract, API-key authentication, retry-safe HTTP handling, and the centralized Nagpur location registry.

Run one source:

```powershell
python simulators/traffic_simulator.py --interval 3 --count 20
python simulators/weather_simulator.py --interval 5 --count 10
python simulators/emergency_simulator.py --count 1 --location "Wardha Road"
python simulators/ambulance_simulator.py --count 1
python simulators/citizen_simulator.py --count 5
python simulators/transport_simulator.py --count 5
python simulators/utility_simulator.py --count 5
```

Run the required deterministic scenarios:

```powershell
python scripts/run_simulators.py --scenario wardha-accident --delay 1
python scripts/run_simulators.py --scenario duplicate
python scripts/run_simulators.py --scenario late
python scripts/run_simulators.py --scenario failure-recovery
```

The Wardha sequence emits heavy rain, 90% congestion, a road accident, four citizen reports, and an ambulance request. They correlate by event time and distance into one incident whose deterministic contributors reach 100/CRITICAL. The other scenarios demonstrate side-effect-free duplicate handling, schema-v2 late-event normalization, and retained delivery recovery after an offline service returns.

## Runtime behavior

- Event sources are used as Kafka keys, which keeps each source's events ordered within a partition.
- Redis uses `SET key value NX EX ttl`; PostgreSQL's event and delivery unique constraints are the concurrency safety net.
- Correlation evaluates only `ACTIVE`/`MONITORING` incidents, a 1 km Haversine radius, a 10-minute event-time window, compatible categories, and a minimum explainable score of 40.
- Late events are marked when receive time trails event time by over 60 seconds; incident timelines always sort by event time.
- Schema v2 adds optional `sequenceNumber` and `metadata`; unsupported versions return `422` before publication.
- Severity is calculated from persisted signals with fixed weights and bands: LOW 0–30, MEDIUM 31–60, HIGH 61–80, CRITICAL 81–100.
- Routing targets are centralized by incident type. Each incident/service pair has at most one delivery row.
- Offline targets retain `PENDING` deliveries. Changing a service back to `ONLINE` atomically marks eligible deliveries `DELIVERED` and broadcasts recovery updates.
- Every Phase 4 processing stage is persisted in `event_provenance`, including Kafka coordinates, correlation reasons, severity contributors, routing targets, delivery results, and processing duration.
- An unavailable broker returns `503 Event fabric temporarily unavailable` within the configured publish deadline; the API continues serving read endpoints in degraded mode and health actively probes the broker.
- Poison messages are published to `city-events-dead-letter` and committed so they do not block a partition.
- Database processing failures are not committed; the consumer seeks to the failed offset and retries.
- WebSocket broadcast failures are isolated from connected clients.
- The frontend opens one socket, reconnects with bounded exponential backoff, deduplicates by `eventId`, and retains at most 500 live events.
- Dashboard throughput, latency, and duplicate rate are calculated from processed events and duplicate observations rather than placeholder values.

## Tests and verification

Kafka and PostgreSQL must be running.

```powershell
python -m pytest -q
alembic check
python -m compileall app simulators scripts
```

From the project root:

```powershell
npm run lint
npm run build
```

Manual acceptance test:

1. Open `/events` and confirm `LIVE STREAM`.
2. Run a simulator in another terminal.
3. Confirm the new `PROCESSED` row appears without reloading.
4. Open `/overview` and confirm events/min, total events, feed, and map markers update.
5. Open event provenance and verify Kafka, Redis deduplication, correlation, severity, routing, delivery, and completion stages.
6. Run the failure-recovery scenario and verify pending delivery/service state changes without reloading.

## TomTom Traffic Setup

Instructions:

1. Generate a TomTom API key.
2. Open `backend/.env`.
3. Set:
   ```env
   ENABLE_REAL_TRAFFIC=true
   TRAFFIC_PROVIDER=tomtom
   TRAFFIC_API_KEY=YOUR_KEY
   TRAFFIC_POLL_INTERVAL_SECONDS=60
   ```
4. Restart backend/collector (`python -m app.collectors.runner` or similar).
5. Check Data Sources page.
6. Confirm TomTom Traffic shows `REAL API` / `ONLINE`.

## Troubleshooting

- Kafka unavailable: run `docker compose ps`, then `docker logs citypulse-kafka`; confirm port `9092` is free.
- Topic mismatch: run `python scripts/create_topics.py`, then inspect with `docker exec citypulse-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic city-events`.
- Database unavailable: confirm `citypulse-postgres` is healthy and `DATABASE_URL` uses host port `55432`.
- Redis unavailable: confirm `citypulse-redis` is healthy and `REDIS_URL=redis://localhost:6379/0`; processing falls back to PostgreSQL deduplication.
- UI reconnecting: confirm the API is running and `VITE_WS_URL=ws://localhost:8000/ws/events`.
- Simulator `401/403`: make `SIMULATOR_API_KEY` match between `.env` and the simulator process.
- Empty database: run `alembic upgrade head` followed by `python -m app.db.seed`.
