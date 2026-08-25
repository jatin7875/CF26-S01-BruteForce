import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import httpx

# Ensure we can import app modules when running as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from app.config import settings
from app.integrations.tomtom import fetch_tomtom_traffic, TomTomIntegrationError
from app.adapters.traffic_adapter import TrafficAdapter

async def main():
    if not settings.enable_real_traffic:
        print("Error: ENABLE_REAL_TRAFFIC is not set to true in .env")
        sys.exit(1)
        
    if not settings.traffic_api_key:
        print("Error: TRAFFIC_API_KEY is not set in .env")
        sys.exit(1)
        
    print("TomTom configuration found")
    
    try:
        data = await fetch_tomtom_traffic(
            lat=settings.city_latitude, 
            lng=settings.city_longitude, 
            api_key=settings.traffic_api_key
        )
        print("TomTom API connection successful")
        
        if not data or "flowSegmentData" not in data:
            print("Error: Invalid or empty traffic response received from TomTom.")
            sys.exit(1)
            
        adapter = TrafficAdapter()
        event = adapter.normalize(data["flowSegmentData"])
        
        if event:
            print(f"Traffic data received successfully (Current Speed: {data['flowSegmentData'].get('currentSpeed')}, Free Flow Speed: {data['flowSegmentData'].get('freeFlowSpeed')})")
            print(f"Normalized Event Type: {event.event_type}, Severity: {event.severity}")
        else:
            print("Traffic data received successfully but did not meet thresholds for a congestion event.")
            
    except TomTomIntegrationError as e:
        print(f"Error: TomTom API connection failed - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
