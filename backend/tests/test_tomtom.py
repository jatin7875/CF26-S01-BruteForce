import pytest
import httpx
from unittest.mock import AsyncMock, patch
from httpx import Response
from app.integrations.tomtom import fetch_tomtom_traffic, TomTomIntegrationError
from app.adapters.traffic_adapter import TrafficAdapter
from app.config import settings

@pytest.fixture
def tomtom_success_response():
    return {
        "flowSegmentData": {
            "currentSpeed": 10,
            "freeFlowSpeed": 50,
            "confidence": 1
        }
    }

@pytest.fixture
def tomtom_normal_traffic_response():
    return {
        "flowSegmentData": {
            "currentSpeed": 45,
            "freeFlowSpeed": 50,
            "confidence": 1
        }
    }

@pytest.mark.asyncio
async def test_fetch_tomtom_success(tomtom_success_response):
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = Response(200, json=tomtom_success_response, request=httpx.Request("GET", "https://test"))
        
        result = await fetch_tomtom_traffic(lat=21.0, lng=79.0, api_key="test_key")
        assert result == tomtom_success_response
        mock_get.assert_called_once()

@pytest.mark.asyncio
async def test_fetch_tomtom_unauthorized():
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = Response(401, json={"error": "Unauthorized"}, request=httpx.Request("GET", "https://test"))
        
        with pytest.raises(TomTomIntegrationError) as excinfo:
            await fetch_tomtom_traffic(lat=21.0, lng=79.0, api_key="test_key")
        
        assert "Unauthorized" in str(excinfo.value)

@pytest.mark.asyncio
async def test_fetch_tomtom_timeout():
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = httpx.TimeoutException("Timeout")
        
        with pytest.raises(TomTomIntegrationError) as excinfo:
            await fetch_tomtom_traffic(lat=21.0, lng=79.0, api_key="test_key")
            
        assert "Timeout" in str(excinfo.value)

def test_traffic_adapter_severe_congestion(tomtom_success_response):
    adapter = TrafficAdapter()
    event = adapter.normalize(tomtom_success_response["flowSegmentData"])
    
    assert event is not None
    assert event.event_type == "SEVERE_CONGESTION"
    assert event.severity == "CRITICAL"
    assert event.category == "TRAFFIC"
    assert event.source_mode == "REAL_API"
    assert event.provider == settings.traffic_provider
    assert event.payload["currentSpeed"] == 10
    assert event.payload["freeFlowSpeed"] == 50

def test_traffic_adapter_normal_traffic(tomtom_normal_traffic_response):
    adapter = TrafficAdapter()
    event = adapter.normalize(tomtom_normal_traffic_response["flowSegmentData"])
    
    # 45/50 = 0.9, which is >= 0.75, so no congestion event should be generated
    assert event is None

def test_traffic_adapter_invalid_data():
    adapter = TrafficAdapter()
    event = adapter.normalize({})
    
    # Missing speed data defaults to 50/50, which is normal traffic
    assert event is None
    
def test_traffic_adapter_deduplication(tomtom_success_response):
    adapter = TrafficAdapter()
    
    event1 = adapter.normalize(tomtom_success_response["flowSegmentData"])
    event2 = adapter.normalize(tomtom_success_response["flowSegmentData"])
    
    # The deduplication logic uses 15 minute buckets.
    # Within the same test execution, these should generate the exact same event ID.
    assert event1.event_id == event2.event_id
