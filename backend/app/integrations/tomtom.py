import logging
from typing import Any

import httpx

logger = logging.getLogger("citypulse.integrations.tomtom")

class TomTomIntegrationError(Exception):
    pass

async def fetch_tomtom_traffic(lat: float, lng: float, api_key: str) -> dict[str, Any] | None:
    """Fetches flow segment data from TomTom API."""
    url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json?key={api_key}&point={lat},{lng}"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            
            if response.status_code in (401, 403):
                logger.error("TomTom Traffic API: Invalid or unauthorized API key")
                raise TomTomIntegrationError("Unauthorized API Key")
            
            response.raise_for_status()
            return response.json()
            
    except httpx.TimeoutException:
        logger.error("TomTom Traffic API: Request timed out")
        raise TomTomIntegrationError("Timeout")
    except httpx.RequestError as exc:
        logger.error(f"TomTom Traffic API: Network error {exc}")
        raise TomTomIntegrationError(f"Network error: {exc}")
    except httpx.HTTPStatusError as exc:
        logger.error(f"TomTom Traffic API: HTTP error {exc.response.status_code}")
        raise TomTomIntegrationError(f"HTTP error {exc.response.status_code}")
    except TomTomIntegrationError:
        raise
    except Exception as exc:
        logger.error(f"TomTom Traffic API: Unexpected error {exc}")
        raise TomTomIntegrationError(str(exc))
