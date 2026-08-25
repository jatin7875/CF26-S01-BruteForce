import asyncio
import time
from uuid import uuid4

import asyncpg
from redis.asyncio import Redis
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.config import settings


async def delete_test_event(event_id: str) -> None:
    url = make_url(settings.database_url)
    connection = await asyncpg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        database=url.database,
    )
    try:
        incident_id = await connection.fetchval("SELECT correlation_id FROM events WHERE event_id = $1", event_id)
        await connection.execute("DELETE FROM duplicate_observations WHERE event_id = $1", event_id)
        await connection.execute("DELETE FROM event_provenance WHERE event_id = $1", event_id)
        await connection.execute("DELETE FROM events WHERE event_id = $1", event_id)
        if incident_id:
            await connection.execute("DELETE FROM incidents WHERE incident_id = $1 AND NOT EXISTS (SELECT 1 FROM incident_events WHERE incident_id = incidents.id)", incident_id)
    finally:
        await connection.close()
    redis = Redis.from_url(settings.redis_url, protocol=2)
    await redis.delete(f"processed:{event_id}")
    await redis.aclose()


def test_health_and_authenticated_identity(client: TestClient, operator_headers: dict[str, str]) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.json()["service"] == "CityPulse API"
    assert health.json()["database"] == "connected"
    assert health.json()["kafka"] == "connected"
    assert health.json()["redis"] == "connected"
    assert health.json()["websocket"] == "available"

    identity = client.get("/api/auth/me", headers=operator_headers)
    assert identity.status_code == 200
    assert identity.json()["role"] == "OPERATOR"


def test_create_get_list_filter_and_suppress_duplicate(
    client: TestClient, operator_headers: dict[str, str]
) -> None:
    event_id = f"EVT-TEST-{uuid4().hex[:12].upper()}"
    payload = {
        "eventId": event_id,
        "eventType": "ROAD_ACCIDENT",
        "category": "TRAFFIC",
        "source": "pytest-traffic-camera",
        "eventTime": "2026-08-24T18:32:10+05:30",
        "location": {"lat": 21.1458, "lng": 79.0882, "name": "Wardha Road"},
        "severity": "HIGH",
        "schemaVersion": 1,
        "payload": {"vehicleCount": 3, "testRecord": True},
    }

    try:
        created = client.post("/api/events", json=payload, headers=operator_headers)
        assert created.status_code == 202
        assert created.json()["eventId"] == event_id
        assert created.json()["status"] == "ACCEPTED"
        assert created.json()["topic"] == "city-events"

        fetched = client.get(f"/api/events/{event_id}")
        deadline = time.monotonic() + 5
        while fetched.status_code == 404 and time.monotonic() < deadline:
            time.sleep(0.05)
            fetched = client.get(f"/api/events/{event_id}")
        assert fetched.status_code == 200
        assert fetched.json()["payload"]["vehicleCount"] == 3
        assert fetched.json()["status"] == "PROCESSED"
        assert fetched.json()["kafkaTopic"] == "city-events"
        assert isinstance(fetched.json()["kafkaPartition"], int)
        assert isinstance(fetched.json()["kafkaOffset"], int)
        assert fetched.json()["processedAt"]
        assert fetched.json()["correlationId"]
        incident_id = fetched.json()["correlationId"]
        incident = client.get(f"/api/incidents/{incident_id}")
        assert incident.status_code == 200
        assert incident.json()["severityScore"] == 30
        assert len(incident.json()["deliveries"]) == 5

        duplicate = client.post("/api/events", json=payload, headers=operator_headers)
        assert duplicate.status_code == 202
        deadline = time.monotonic() + 5
        provenance = client.get(f"/api/events/{event_id}/provenance")
        while not any(step.get("stage") == "DUPLICATE_DETECTED" for step in provenance.json()["steps"]) and time.monotonic() < deadline:
            time.sleep(0.05)
            provenance = client.get(f"/api/events/{event_id}/provenance")
        assert any(step.get("stage") == "DUPLICATE_DETECTED" for step in provenance.json()["steps"])

        listing = client.get(
            "/api/events",
            params={"page": 1, "pageSize": 5, "search": event_id, "severity": "HIGH"},
        )
        assert listing.status_code == 200
        body = listing.json()
        assert body["page"] == 1
        assert body["pageSize"] == 5
        assert body["total"] == 1
        assert body["items"][0]["eventId"] == event_id
    finally:
        asyncio.run(delete_test_event(event_id))
