import hashlib
from typing import Any
from app.adapters.base_adapter import BaseAdapter
from app.schemas.event import EventEnvelope, Location
from app.config import settings
from app.utils.datetime import utc_now

class WeatherAdapter(BaseAdapter):
    def normalize(self, raw_data: Any) -> EventEnvelope | None:
        current = raw_data.get("current", {})
        if not current:
            return None
            
        precipitation = current.get("precipitation", 0)
        wind_speed = current.get("wind_speed_10m", 0)
        temperature = current.get("temperature_2m", 0)
        
        event_type = None
        severity = "LOW"
        
        if precipitation > 10:
            event_type = "HEAVY_RAIN"
            severity = "HIGH"
        elif wind_speed > 40:
            event_type = "STRONG_WIND"
            severity = "HIGH"
        elif temperature > 40:
            event_type = "EXTREME_HEAT"
            severity = "MEDIUM"
            
        if not event_type:
            return None
            
        # Deduplication strategy: deterministic event_id per hour
        time_bucket = utc_now().replace(minute=0, second=0, microsecond=0).isoformat()
        stable_key = f"{settings.weather_provider}-{event_type}-{settings.city_name}-{time_bucket}"
        event_id = f"EVT-W-{hashlib.md5(stable_key.encode()).hexdigest()[:8].upper()}"
        
        return EventEnvelope(
            event_id=event_id,
            event_type=event_type,
            category="WEATHER",
            source="weather-collector",
            source_mode="REAL_API",
            provider=settings.weather_provider,
            event_time=utc_now(),
            received_at=utc_now(),
            location=Location(lat=settings.city_latitude, lng=settings.city_longitude, name=settings.city_name),
            severity=severity,
            schema_version=2,
            payload={
                "precipitationMm": precipitation,
                "windSpeedKmh": wind_speed,
                "temperatureC": temperature,
            },
            metadata={"collector": "weather"}
        )
