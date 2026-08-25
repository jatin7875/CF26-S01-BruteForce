import asyncio
import logging
import httpx

from app.config import settings
from app.adapters.weather_adapter import WeatherAdapter
from app.adapters.air_quality_adapter import AirQualityAdapter
from app.adapters.traffic_adapter import TrafficAdapter
from app.integrations.tomtom import fetch_tomtom_traffic, TomTomIntegrationError
from app.kafka.producer import kafka_producer
from app.redis.client import redis_client

logger = logging.getLogger("citypulse.collectors")

async def fetch_weather():
    if not settings.enable_real_weather:
        return
        
    adapter = WeatherAdapter()
    url = f"https://api.open-meteo.com/v1/forecast?latitude={settings.city_latitude}&longitude={settings.city_longitude}&current=temperature_2m,precipitation,wind_speed_10m"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            event = adapter.normalize(data)
            if event:
                await kafka_producer.publish_event(event)
                
            await redis_client.set_value(f"health:source:{settings.weather_provider}", "ONLINE", ttl=3600)
    except Exception as exc:
        logger.warning(f"Failed to fetch weather: {exc}")
        await redis_client.set_value(f"health:source:{settings.weather_provider}", "DEGRADED", ttl=3600)

async def fetch_air_quality():
    if not settings.enable_air_quality:
        return
        
    adapter = AirQualityAdapter()
    url = f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={settings.city_latitude}&longitude={settings.city_longitude}&current=pm10,pm2_5,us_aqi"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            event = adapter.normalize(data)
            if event:
                await kafka_producer.publish_event(event)
                
            await redis_client.set_value(f"health:source:{settings.air_quality_provider}_aq", "ONLINE", ttl=3600)
    except Exception as exc:
        logger.warning(f"Failed to fetch air quality: {exc}")
        await redis_client.set_value(f"health:source:{settings.air_quality_provider}_aq", "DEGRADED", ttl=3600)

async def fetch_traffic():
    if not settings.enable_real_traffic:
        return
        
    if not settings.traffic_api_key:
        logger.warning("[TRAFFIC] TomTom traffic integration is enabled but TRAFFIC_API_KEY is missing.")
        await redis_client.set_value(f"health:source:{settings.traffic_provider}", "NOT_CONFIGURED", ttl=3600)
        return
        
    adapter = TrafficAdapter()
    
    try:
        data = await fetch_tomtom_traffic(
            lat=settings.city_latitude, 
            lng=settings.city_longitude, 
            api_key=settings.traffic_api_key
        )
        
        flow_data = data.get("flowSegmentData", {}) if data else {}
        
        event = adapter.normalize(flow_data)
        if event:
            await kafka_producer.publish_event(event)
            
        await redis_client.set_value(f"health:source:{settings.traffic_provider}", "ONLINE", ttl=3600)
    except TomTomIntegrationError as exc:
        logger.warning(f"Failed to fetch traffic from TomTom: {exc}")
        await redis_client.set_value(f"health:source:{settings.traffic_provider}", "DEGRADED", ttl=3600)
    except Exception as exc:
        logger.warning(f"Unexpected error in traffic collector: {exc}")
        await redis_client.set_value(f"health:source:{settings.traffic_provider}", "DEGRADED", ttl=3600)
