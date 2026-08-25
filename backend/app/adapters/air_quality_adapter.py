import hashlib
from typing import Any
from app.adapters.base_adapter import BaseAdapter
from app.schemas.event import EventEnvelope, Location
from app.config import settings
from app.utils.datetime import utc_now

class AirQualityAdapter(BaseAdapter):
    def normalize(self, raw_data: Any) -> EventEnvelope | None:
        current = raw_data.get("current", {})
        if not current:
            return None
            
        # Open-Meteo Air Quality standardizes these
        pm2_5 = current.get("pm2_5", 0)
        pm10 = current.get("pm10", 0)
        aqi = current.get("us_aqi", 0)
        
        event_type = None
        severity = "LOW"
        
        if aqi > 300:
            event_type = "HAZARDOUS_AIR_QUALITY"
            severity = "CRITICAL"
        elif aqi > 200:
            event_type = "VERY_POOR_AIR_QUALITY"
            severity = "HIGH"
        elif aqi > 100:
            event_type = "POOR_AIR_QUALITY"
            severity = "MEDIUM"
            
        if not event_type:
            return None
            
        # Deduplication strategy: deterministic event_id per 3 hours
        hour_bucket = (utc_now().hour // 3) * 3
        time_bucket = utc_now().replace(hour=hour_bucket, minute=0, second=0, microsecond=0).isoformat()
        stable_key = f"{settings.air_quality_provider}-{event_type}-{settings.city_name}-{time_bucket}"
        event_id = f"EVT-AQ-{hashlib.md5(stable_key.encode()).hexdigest()[:8].upper()}"
        
        return EventEnvelope(
            event_id=event_id,
            event_type=event_type,
            category="ENVIRONMENT",  # Or WEATHER depending on mapping
            source="air-quality-collector",
            source_mode="REAL_API",
            provider=settings.air_quality_provider,
            event_time=utc_now(),
            received_at=utc_now(),
            location=Location(lat=settings.city_latitude, lng=settings.city_longitude, name=settings.city_name),
            severity=severity,
            schema_version=2,
            payload={
                "pm2_5": pm2_5,
                "pm10": pm10,
                "aqi": aqi,
            },
            metadata={"collector": "air_quality"}
        )
