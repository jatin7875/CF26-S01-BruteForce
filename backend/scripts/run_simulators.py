import argparse
import asyncio
import os
import sys
from pathlib import Path
from datetime import UTC, datetime, timedelta

import httpx
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from simulators.ambulance_simulator import SPEC as AMBULANCE
from simulators.base_simulator import BaseSimulator
from simulators.citizen_simulator import SPEC as CITIZEN
from simulators.traffic_simulator import SPEC as TRAFFIC
from simulators.transport_simulator import SPEC as TRANSPORT
from simulators.weather_simulator import SPEC as WEATHER

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


async def run_accident_scenario(*, api_url: str, api_key: str, delay: float) -> None:
    steps = (
        (WEATHER, "HEAVY_RAIN", "weather-station-nagpur-01", {"rainfallMm": 38}),
        (TRAFFIC, "CONGESTION_90_PERCENT", "traffic-sensor-11", {"occupancyPercent": 90}),
        (TRAFFIC, "ROAD_ACCIDENT", "traffic-camera-23", {"vehicleCount": 3, "cameraConfidence": 0.96}),
        (CITIZEN, "ACCIDENT_REPORT", "citizen-app", {"reports": 4}),
        (AMBULANCE, "AMBULANCE_REQUEST", "ambulance-network", {"priority": "P1"}),
    )
    async with httpx.AsyncClient(timeout=10) as client:
        for index, (spec, event_type, source, payload) in enumerate(steps):
            if index:
                await asyncio.sleep(delay)
            simulator = BaseSimulator(spec, api_url=api_url, api_key=api_key, source=source, location="Wardha Road")
            event = simulator.build_event(event_type=event_type, payload={**payload, "scenario": "wardha-road-accident", "sequence": index + 1})
            await simulator.send(client, event)


async def run_duplicate_scenario(*, api_url: str, api_key: str) -> None:
    simulator = BaseSimulator(TRAFFIC, api_url=api_url, api_key=api_key, source="traffic-camera-duplicate-demo", location="Wardha Road")
    event = simulator.build_event(event_type="ROAD_ACCIDENT", payload={"scenario": "duplicate", "expected": "one event and one incident side effect"})
    async with httpx.AsyncClient(timeout=10) as client:
        await simulator.send(client, event)
        await simulator.send(client, event)


async def run_late_scenario(*, api_url: str, api_key: str) -> None:
    simulator = BaseSimulator(TRAFFIC, api_url=api_url, api_key=api_key, source="traffic-sensor-late-demo", location="Wardha Road")
    event = simulator.build_event(event_type="CONGESTION_HIGH", payload={"scenario": "late-event", "expected": "event-time correlation"})
    event.update({
        "eventTime": (datetime.now(UTC) - timedelta(minutes=5)).isoformat(),
        "schemaVersion": 2,
        "sequenceNumber": 42,
        "metadata": {"producerVersion": "2.0", "replayed": True},
    })
    async with httpx.AsyncClient(timeout=10) as client:
        await simulator.send(client, event)


async def run_failure_recovery_scenario(*, api_url: str, api_key: str, username: str, password: str) -> None:
    simulator = BaseSimulator(TRANSPORT, api_url=api_url, api_key=api_key, source="city-bus-recovery-demo", location="Hingna")
    event = simulator.build_event(event_type="BUS_DELAY", payload={"scenario": "failure-recovery", "expected": "pending then delivered"})
    async with httpx.AsyncClient(timeout=10) as client:
        login = await client.post(f"{api_url}/auth/login", json={"username": username, "password": password})
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['accessToken']}"}
        offline = await client.patch(f"{api_url}/services/TRANSPORT-01/status", json={"status": "OFFLINE"}, headers=headers)
        offline.raise_for_status()
        await simulator.send(client, event)
        await asyncio.sleep(1)
        online = await client.patch(f"{api_url}/services/TRANSPORT-01/status", json={"status": "ONLINE"}, headers=headers)
        online.raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run scripted CityPulse simulator scenarios")
    parser.add_argument("--scenario", choices=("wardha-accident", "accident", "duplicate", "late", "failure-recovery"), default="wardha-accident")
    parser.add_argument("--delay", type=float, default=5, help="Seconds between scenario events")
    parser.add_argument("--api-url", default=os.getenv("CITYPULSE_API_URL", "http://localhost:8000/api"))
    parser.add_argument("--api-key", default=os.getenv("SIMULATOR_API_KEY"))
    parser.add_argument("--username", default=os.getenv("CITYPULSE_OPERATOR_USERNAME", "operator"))
    parser.add_argument("--password", default=os.getenv("CITYPULSE_OPERATOR_PASSWORD", "citypulse-operator"))
    args = parser.parse_args()
    if not args.api_key:
        parser.error("SIMULATOR_API_KEY or --api-key is required")
    if args.scenario in ("wardha-accident", "accident"):
        coroutine = run_accident_scenario(api_url=args.api_url, api_key=args.api_key, delay=max(args.delay, 0))
    elif args.scenario == "duplicate":
        coroutine = run_duplicate_scenario(api_url=args.api_url, api_key=args.api_key)
    elif args.scenario == "late":
        coroutine = run_late_scenario(api_url=args.api_url, api_key=args.api_key)
    else:
        coroutine = run_failure_recovery_scenario(api_url=args.api_url, api_key=args.api_key, username=args.username, password=args.password)
    asyncio.run(coroutine)
