import argparse
import asyncio
import logging
import os
import random
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import load_dotenv

try:
    from simulators.locations import LOCATIONS
except ModuleNotFoundError:
    from locations import LOCATIONS

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("citypulse.simulator")


@dataclass(frozen=True)
class SimulatorSpec:
    name: str
    category: str
    event_types: tuple[str, ...]
    sources: tuple[str, ...]


class BaseSimulator:
    def __init__(self, spec: SimulatorSpec, *, api_url: str, api_key: str, source: str | None = None, location: str | None = None) -> None:
        self.spec = spec
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.source = source
        self.location = location

    def build_event(self, *, event_type: str | None = None, source: str | None = None, location: str | None = None, payload: dict | None = None) -> dict:
        selected_type = event_type or random.choice(self.spec.event_types)
        selected_source = source or self.source or random.choice(self.spec.sources)
        selected_location = LOCATIONS[location or self.location] if location or self.location else random.choice(tuple(LOCATIONS.values()))
        severity = "CRITICAL" if selected_type in {"FIRE_ALERT", "AMBULANCE_REQUEST"} else "HIGH" if selected_type in {"ROAD_ACCIDENT", "FLOOD_WARNING", "POWER_OUTAGE"} else random.choice(("LOW", "MEDIUM", "MEDIUM", "HIGH"))
        now = datetime.now(UTC)
        return {
            "eventId": f"EVT-{now:%Y%m%d}-{uuid4().hex[:12].upper()}",
            "eventType": selected_type,
            "category": self.spec.category,
            "source": selected_source,
            "sourceMode": "SIMULATED",
            "eventTime": now.isoformat(),
            "location": selected_location,
            "severity": severity,
            "schemaVersion": 2,
            "correlationId": None,
            "payload": payload or {"simulator": self.spec.name, "mode": "random"},
        }

    async def send(self, client: httpx.AsyncClient, event: dict) -> dict:
        response = await client.post(f"{self.api_url}/events", json=event, headers={"X-API-Key": self.api_key})
        if response.status_code != 202:
            logger.error("[%s] rejected eventId=%s status=%s detail=%s", self.spec.name, event["eventId"], response.status_code, response.text)
            response.raise_for_status()
        result = response.json()
        logger.info("[%s] accepted eventId=%s type=%s source=%s", self.spec.name, event["eventId"], event["eventType"], event["source"])
        return result

    async def run(self, *, interval: float, count: int) -> None:
        async with httpx.AsyncClient(timeout=10) as client:
            for index in range(count):
                await self.send(client, self.build_event())
                if index < count - 1:
                    await asyncio.sleep(interval)


def run_cli(spec: SimulatorSpec) -> None:
    parser = argparse.ArgumentParser(description=f"Run the CityPulse {spec.name} simulator")
    parser.add_argument("--interval", type=float, default=3, help="Seconds between events")
    parser.add_argument("--count", type=int, default=10, help="Number of events to emit")
    parser.add_argument("--source", choices=spec.sources)
    parser.add_argument("--location", choices=tuple(LOCATIONS))
    parser.add_argument("--api-url", default=os.getenv("CITYPULSE_API_URL", "http://localhost:8000/api"))
    parser.add_argument("--api-key", default=os.getenv("SIMULATOR_API_KEY"))
    args = parser.parse_args()
    if not args.api_key:
        parser.error("SIMULATOR_API_KEY or --api-key is required")
    simulator = BaseSimulator(spec, api_url=args.api_url, api_key=args.api_key, source=args.source, location=args.location)
    asyncio.run(simulator.run(interval=max(args.interval, 0), count=max(args.count, 1)))
