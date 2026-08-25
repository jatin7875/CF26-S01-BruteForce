"""Safely remove only scenario-tagged development/demo events."""

import argparse
import asyncio
import sys
from pathlib import Path

import asyncpg
from dotenv import load_dotenv
from redis.asyncio import Redis
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
load_dotenv(BACKEND / ".env")

from app.config import settings

DEMO_SCENARIOS = ("citypulse-demo-%", "wardha-road-accident", "duplicate", "late-event", "failure-recovery")
SEED_INCIDENTS = {"INC-401", "INC-398", "INC-392", "INC-389", "INC-382", "INC-377"}


async def reset(confirmed: bool, include_load: bool) -> None:
    if settings.app_env.lower() not in {"development", "dev", "demo", "test"}:
        raise SystemExit("Refusing demo reset outside development/demo/test APP_ENV")
    url = make_url(settings.database_url)
    connection = await asyncpg.connect(host=url.host, port=url.port, user=url.username, password=url.password, database=url.database)
    try:
        patterns = list(DEMO_SCENARIOS) + (["citypulse-load-%"] if include_load else [])
        rows = await connection.fetch("SELECT id, event_id, correlation_id FROM events WHERE payload->>'scenario' LIKE ANY($1::text[])", patterns)
        event_ids = [row["event_id"] for row in rows]
        incident_ids = sorted({row["correlation_id"] for row in rows if row["correlation_id"]})
        print(f"Matched {len(event_ids)} scenario events across {len(incident_ids)} incidents.")
        if not confirmed:
            print("Dry run only. Re-run with --yes to delete these development records.")
            return
        async with connection.transaction():
            if event_ids:
                await connection.execute("DELETE FROM duplicate_observations WHERE event_id = ANY($1::text[])", event_ids)
                await connection.execute("DELETE FROM event_provenance WHERE event_id = ANY($1::text[])", event_ids)
                await connection.execute("DELETE FROM events WHERE event_id = ANY($1::text[])", event_ids)
            removable = [item for item in incident_ids if item not in SEED_INCIDENTS]
            if removable:
                await connection.execute("DELETE FROM replay_sessions WHERE incident_id = ANY($1::text[])", removable)
                await connection.execute("DELETE FROM incidents WHERE incident_id = ANY($1::text[]) AND NOT EXISTS (SELECT 1 FROM incident_events WHERE incident_events.incident_id = incidents.id)", removable)
        redis = Redis.from_url(settings.redis_url, protocol=2)
        try:
            if event_ids:
                keys = [key for event_id in event_ids for key in (f"citypulse:dedup:{event_id}", f"processed:{event_id}")]
                await redis.delete(*keys)
        finally:
            await redis.aclose()
        print(f"Removed {len(event_ids)} development scenario events. Seed and non-demo data were preserved.")
    finally:
        await connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reset only CityPulse development demo data")
    parser.add_argument("--yes", action="store_true", help="Confirm the scoped deletion")
    parser.add_argument("--include-load", action="store_true", help="Also remove events tagged as k6 load data")
    args = parser.parse_args()
    asyncio.run(reset(args.yes, args.include_load))
