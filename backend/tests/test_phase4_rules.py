from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.processors.normalization import normalize_event
from app.rules.category_rules import categories_compatible
from app.rules.severity_rules import severity_level
from app.schemas.event import EventEnvelope
from app.utils.geo import haversine_km


def test_haversine_and_category_compatibility() -> None:
    assert haversine_km(21.1458, 79.0882, 21.1458, 79.0882) == 0
    assert haversine_km(21.1458, 79.0882, 21.1510, 79.0900) < 1
    assert categories_compatible("TRAFFIC", {"WEATHER"})
    assert not categories_compatible("TRAFFIC", {"UTILITY"})


@pytest.mark.parametrize(("score", "level"), ((0, "LOW"), (30, "LOW"), (31, "MEDIUM"), (60, "MEDIUM"), (61, "HIGH"), (80, "HIGH"), (81, "CRITICAL"), (100, "CRITICAL")))
def test_deterministic_severity_bands(score: int, level: str) -> None:
    assert severity_level(score) == level


def test_schema_v2_late_normalization_and_unsupported_schema() -> None:
    received = datetime.now(UTC)
    normalized = normalize_event(EventEnvelope.model_validate({
        "eventId": "EVT-RULE-LATE",
        "eventType": " congestion high ",
        "category": "TRAFFIC",
        "source": "traffic-sensor",
        "eventTime": (received - timedelta(seconds=90)).isoformat(),
        "receivedAt": received.isoformat(),
        "location": {"lat": 21.1458, "lng": 79.0882, "name": "Wardha Road"},
        "severity": "MEDIUM",
        "schemaVersion": 2,
        "sequenceNumber": 7,
        "metadata": {"producer": "v2"},
    }))
    assert normalized.event_type == "CONGESTION_HIGH"
    assert normalized.is_late
    assert normalized.sequence_number == 7
    assert normalized.event_metadata == {"producer": "v2"}

    with pytest.raises(ValidationError, match="Unsupported schema version"):
        EventEnvelope.model_validate({
            "eventId": "EVT-RULE-UNSUPPORTED",
            "eventType": "ROAD_ACCIDENT",
            "category": "TRAFFIC",
            "source": "sensor",
            "eventTime": received.isoformat(),
            "receivedAt": received.isoformat(),
            "location": {"lat": 21.1, "lng": 79.1, "name": "Nagpur"},
            "severity": "HIGH",
            "schemaVersion": 3,
        })
