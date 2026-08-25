"""Run the repeatable Phase 5 CityPulse demonstration through real APIs."""

import argparse
import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

WARDHA = {"lat": 21.1034, "lng": 79.0712, "name": "Wardha Road"}


def event(*, event_type: str, category: str, source: str, severity: str, event_time: datetime, sequence: int, scenario: str, location: dict = WARDHA, payload: dict | None = None) -> dict:
    return {
        "eventId": f"EVT-DEMO-{uuid4().hex[:16].upper()}",
        "eventType": event_type,
        "category": category,
        "source": source,
        "eventTime": event_time.isoformat(),
        "location": location,
        "severity": severity,
        "schemaVersion": 2,
        "sequenceNumber": sequence,
        "metadata": {"producerVersion": "5.0", "demo": True},
        "payload": {"scenario": scenario, "sequence": sequence, **(payload or {})},
    }


async def wait_for_event(client: httpx.AsyncClient, api_url: str, headers: dict, event_id: str) -> dict:
    for _ in range(100):
        response = await client.get(f"{api_url}/events/{event_id}", headers=headers)
        if response.status_code == 200:
            return response.json()
        await asyncio.sleep(0.1)
    raise RuntimeError(f"Timed out waiting for {event_id}")


async def send(client: httpx.AsyncClient, api_url: str, api_key: str, payload: dict) -> None:
    response = await client.post(f"{api_url}/events", headers={"X-API-Key": api_key}, json=payload)
    response.raise_for_status()
    print(f"  accepted {payload['eventType']:<28} {payload['eventId']}")


async def run(args: argparse.Namespace) -> None:
    base = datetime.now(UTC)
    definitions = (
        ("HEAVY_RAIN", "WEATHER", "weather-station-nagpur-01", "MEDIUM", {"rainfallMm": 38}),
        ("CONGESTION_90_PERCENT", "TRAFFIC", "traffic-sensor-WR11", "MEDIUM", {"occupancyPercent": 90}),
        ("ROAD_ACCIDENT", "TRAFFIC", "traffic-camera-23", "HIGH", {"vehicleCount": 3, "confidence": 0.96}),
        ("CITIZEN_ACCIDENT_REPORT", "CITIZEN", "citizen-app", "HIGH", {"reports": 4}),
        ("AMBULANCE_REQUEST", "EMERGENCY", "ambulance-network", "CRITICAL", {"priority": "P1"}),
    )
    events = [event(event_type=kind, category=category, source=source, severity=severity, event_time=base + timedelta(seconds=index * max(args.delay, 1)), sequence=index + 1, scenario="citypulse-demo-wardha-road", payload=payload) for index, (kind, category, source, severity, payload) in enumerate(definitions)]
    async with httpx.AsyncClient(timeout=20) as client:
        login = await client.post(f"{args.api_url}/auth/login", json={"username": args.username, "password": args.password})
        login.raise_for_status()
        user_headers = {"Authorization": f"Bearer {login.json()['accessToken']}"}
        print("Wardha Road Critical Accident")
        for index, payload in enumerate(events):
            if index: await asyncio.sleep(args.delay)
            await send(client, args.api_url, args.api_key, payload)
        processed = await wait_for_event(client, args.api_url, user_headers, events[-1]["eventId"])
        incident_id = processed["correlationId"]
        incident = (await client.get(f"{args.api_url}/incidents/{incident_id}", headers=user_headers)).json()
        print(f"  incident {incident_id}: {incident['severityLevel']} {incident['severityScore']}/100, {incident['eventCount']} correlated events")
        if not args.full_story:
            return

        print("Duplicate suppression")
        await send(client, args.api_url, args.api_key, events[2])
        await asyncio.sleep(0.8)
        unchanged = (await client.get(f"{args.api_url}/incidents/{incident_id}", headers=user_headers)).json()
        print(f"  event count remains {unchanged['eventCount']}; severity remains {unchanged['severityScore']}/100")

        print("Late event-time ordering")
        late = event(event_type="CITIZEN_ACCIDENT_REPORT", category="CITIZEN", source="citizen-app-late", severity="HIGH", event_time=base + timedelta(seconds=2), sequence=6, scenario="citypulse-demo-late", payload={"reports": 1, "late": True})
        await send(client, args.api_url, args.api_key, late)
        await wait_for_event(client, args.api_url, user_headers, late["eventId"])
        print(f"  late event stored at original eventTime {late['eventTime']}")

        print("Police failure and automatic recovery")
        offline = await client.patch(f"{args.api_url}/services/POLICE-01/status", headers=user_headers, json={"status": "OFFLINE"}); offline.raise_for_status()
        failure = event(event_type="ROAD_ACCIDENT", category="TRAFFIC", source="traffic-camera-recovery", severity="HIGH", event_time=datetime.now(UTC), sequence=1, scenario="citypulse-demo-recovery", location={"lat": 21.1801, "lng": 79.1150, "name": "Kamptee Road"}, payload={"recoveryDemo": True})
        await send(client, args.api_url, args.api_key, failure)
        failure_event = await wait_for_event(client, args.api_url, user_headers, failure["eventId"])
        recovery_incident = (await client.get(f"{args.api_url}/incidents/{failure_event['correlationId']}", headers=user_headers)).json()
        police_pending = next(item for item in recovery_incident["deliveries"] if item["service"] == "Police")
        print(f"  Police delivery before recovery: {police_pending['status']}")
        online = await client.patch(f"{args.api_url}/services/POLICE-01/status", headers=user_headers, json={"status": "ONLINE"}); online.raise_for_status()
        await asyncio.sleep(0.5)
        recovered = (await client.get(f"{args.api_url}/incidents/{failure_event['correlationId']}", headers=user_headers)).json()
        police_recovered = next(item for item in recovered["deliveries"] if item["service"] == "Police")
        print(f"  Police delivery after recovery:  {police_recovered['status']} (recoveredAt={police_recovered['recoveredAt']})")
        print(f"Demo complete. Open incident {incident_id}, provenance {events[-1]['eventId']}, then Replay Studio.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the real CityPulse Phase 5 demo story")
    parser.add_argument("--api-url", default=os.getenv("CITYPULSE_API_URL", "http://localhost:8000/api"))
    parser.add_argument("--api-key", default=os.getenv("SIMULATOR_API_KEY"))
    parser.add_argument("--username", default=os.getenv("CITYPULSE_OPERATOR_USERNAME", "operator"))
    parser.add_argument("--password", default=os.getenv("CITYPULSE_OPERATOR_PASSWORD"))
    parser.add_argument("--delay", type=float, default=5)
    parser.add_argument("--full-story", action="store_true", help="Also demonstrate duplicate, late-event, and service recovery behavior")
    parsed = parser.parse_args()
    if not parsed.api_key: parser.error("SIMULATOR_API_KEY is required")
    if not parsed.password: parser.error("CITYPULSE_OPERATOR_PASSWORD is required")
    asyncio.run(run(parsed))
