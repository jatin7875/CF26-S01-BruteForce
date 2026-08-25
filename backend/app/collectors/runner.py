import asyncio
import logging

from app.config import settings
from app.redis.client import redis_client
from app.kafka.producer import kafka_producer
from app.collectors.collectors import fetch_weather, fetch_air_quality, fetch_traffic

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("citypulse.collectors.runner")

async def run_collectors():
    await redis_client.start()
    await kafka_producer.start()
    
    logger.info("Starting collector runner...")
    
    async def poll_weather():
        while True:
            await fetch_weather()
            await asyncio.sleep(settings.weather_poll_interval_seconds)

    async def poll_air_quality():
        # Open-Meteo Air Quality doesn't have a separate poll interval in config, using weather's
        while True:
            await fetch_air_quality()
            await asyncio.sleep(settings.weather_poll_interval_seconds)
            
    async def poll_traffic():
        while True:
            await fetch_traffic()
            await asyncio.sleep(settings.traffic_poll_interval_seconds)

    tasks = []
    
    if settings.enable_real_weather:
        tasks.append(asyncio.create_task(poll_weather()))
        
    if settings.enable_air_quality:
        tasks.append(asyncio.create_task(poll_air_quality()))
        
    if settings.enable_real_traffic:
        tasks.append(asyncio.create_task(poll_traffic()))
        
    if tasks:
        await asyncio.gather(*tasks)
    else:
        logger.info("No collectors enabled. Exiting runner.")

if __name__ == "__main__":
    try:
        asyncio.run(run_collectors())
    except KeyboardInterrupt:
        logger.info("Collector runner stopped.")
