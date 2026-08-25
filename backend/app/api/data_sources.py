import logging
from typing import Any

from fastapi import APIRouter

from app.config import settings
from app.redis.client import redis_client
from app.schemas import ApiModel

logger = logging.getLogger("citypulse.data_sources")
router = APIRouter(prefix="/data-sources", tags=["DataSources"])

class DataSourceResponse(ApiModel):
    name: str
    category: str
    mode: str
    status: str
    updated_at: str | None = None

@router.get("", response_model=list[DataSourceResponse])
async def get_data_sources() -> list[DataSourceResponse]:
    sources = []
    
    # Weather (Real API)
    weather_status = "NOT CONFIGURED"
    if settings.enable_real_weather:
        weather_status = "ONLINE"
        last_fetch = await redis_client.get_value(f"health:source:{settings.weather_provider}")
        if last_fetch and last_fetch == "DEGRADED":
            weather_status = "DEGRADED"

    sources.append(
        DataSourceResponse(
            name="Open-Meteo Weather" if settings.weather_provider == "open-meteo" else settings.weather_provider.capitalize(),
            category="WEATHER",
            mode="REAL_API",
            status=weather_status
        )
    )
    
    # Air Quality (Real API)
    aq_status = "NOT CONFIGURED"
    if settings.enable_air_quality:
        aq_status = "ONLINE"
        last_fetch = await redis_client.get_value(f"health:source:{settings.air_quality_provider}_aq")
        if last_fetch and last_fetch == "DEGRADED":
            aq_status = "DEGRADED"
            
    sources.append(
        DataSourceResponse(
            name="Open-Meteo Air Quality" if settings.air_quality_provider == "open-meteo" else settings.air_quality_provider.capitalize(),
            category="ENVIRONMENT",
            mode="REAL_API",
            status=aq_status
        )
    )

    # Traffic (Real API)
    traffic_status = "NOT CONFIGURED"
    if settings.enable_real_traffic and settings.traffic_api_key:
        traffic_status = "ONLINE"
        last_fetch = await redis_client.get_value(f"health:source:{settings.traffic_provider}")
        if last_fetch and last_fetch == "DEGRADED":
            traffic_status = "DEGRADED"
            
    sources.append(
        DataSourceResponse(
            name="TomTom Traffic" if settings.traffic_provider == "tomtom" else settings.traffic_provider.capitalize(),
            category="TRAFFIC",
            mode="REAL_API",
            status=traffic_status
        )
    )

    # Citizen Reports
    sources.append(
        DataSourceResponse(
            name="Citizen Reports",
            category="CITIZEN",
            mode="USER_REPORTED",
            status="ONLINE"
        )
    )
    
    # Simulators
    if settings.enable_ambulance_simulator:
        sources.append(
            DataSourceResponse(
                name="Ambulance Simulator",
                category="EMERGENCY",
                mode="SIMULATED",
                status="ONLINE"
            )
        )
        
    if settings.enable_emergency_simulator:
        sources.append(
            DataSourceResponse(
                name="Emergency Simulator",
                category="EMERGENCY",
                mode="SIMULATED",
                status="ONLINE"
            )
        )
        
    return sources
