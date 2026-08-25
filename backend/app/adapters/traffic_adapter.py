import hashlib
from typing import Any
from app.adapters.base_adapter import BaseAdapter
from app.schemas.event import EventEnvelope, Location
from app.config import settings
from app.utils.datetime import utc_now

class TrafficAdapter(BaseAdapter):
    def normalize(self, raw_data: Any) -> EventEnvelope | None:
        # Example TomTom response or similar mocked response structure
        current_speed = raw_data.get("currentSpeed", 50)
        free_flow_speed = raw_data.get("freeFlowSpeed", 50)
        
        event_type = None
        severity = "LOW"
        
        if current_speed > 0 and free_flow_speed > 0:
            ratio = current_speed / free_flow_speed
            if ratio < 0.25:
                event_type = "SEVERE_CONGESTION"
                severity = "CRITICAL"
            elif ratio < 0.50:
                event_type = "HIGH_CONGESTION"
                severity = "HIGH"
            elif ratio < 0.75:
                event_type = "MODERATE_CONGESTION"
                severity = "MEDIUM"
                
        if not event_type:
            return None
            
        # Deduplication strategy: deterministic event_id per 15 minutes
        minute_bucket = (utc_now().minute // 15) * 15
        time_bucket = utc_now().replace(minute=minute_bucket, second=0, microsecond=0).isoformat()
        stable_key = f"{settings.traffic_provider}-{event_type}-{settings.city_name}-{time_bucket}"
        event_id = f"EVT-TR-{hashlib.md5(stable_key.encode()).hexdigest()[:8].upper()}"
        
        return EventEnvelope(
            event_id=event_id,
            event_type=event_type,
            category="TRAFFIC",
            source="traffic-collector",
            source_mode="REAL_API",
            provider=settings.traffic_provider,
            event_time=utc_now(),
            received_at=utc_now(),
            location=Location(lat=settings.city_latitude, lng=settings.city_longitude, name=settings.city_name),
            severity=severity,
            schema_version=2,
            payload={
                "currentSpeed": current_speed,
                "freeFlowSpeed": free_flow_speed,
            },
            metadata={"collector": "traffic"}
        )
