import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.delivery import Delivery
from app.models.event import Event
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.models.service import Service
from app.models.user import User
from app.config import settings


def at(hour: int, minute: int, second: int = 0) -> datetime:
    return datetime(2026, 8, 24, hour, minute, second, tzinfo=UTC)


INCIDENTS = [
    ("INC-401", "Major Road Accident", "Coordinated response to a multi-vehicle collision during heavy rain.", 100, "CRITICAL", "ACTIVE", 21.1034, 79.0712, "Wardha Road", at(13, 0, 2), at(13, 6, 2), 5),
    ("INC-398", "Urban Flooding", "Water accumulation affecting residential roads and transit.", 78, "HIGH", "ACTIVE", 21.0896, 79.0705, "Manish Nagar", at(12, 48), at(12, 58, 44), 8),
    ("INC-392", "Power Outage", "Distribution feeder interruption under active monitoring.", 52, "MEDIUM", "MONITORING", 21.1394, 79.0552, "Dharampeth", at(12, 44), at(12, 57, 18), 3),
    ("INC-389", "Bus Network Disruption", "Multiple routes delayed near the central interchange.", 46, "MEDIUM", "ACTIVE", 21.1452, 79.0882, "Sitabuldi", at(12, 40), at(12, 55, 9), 6),
    ("INC-382", "Water Pipeline Failure", "Pressure loss indicates a municipal distribution leak.", 67, "HIGH", "ACTIVE", 21.1547, 79.0747, "Civil Lines", at(12, 28), at(12, 52, 51), 4),
    ("INC-377", "Traffic Congestion", "Airport corridor congestion cleared after signal intervention.", 28, "LOW", "RESOLVED", 21.0922, 79.0472, "Airport Road", at(12, 14), at(12, 50, 34), 7),
]

PRIMARY_EVENTS = [
    ("EVT-2026-10478", "HEAVY_RAIN", "WEATHER", "weather-station-08", at(13, 0, 2), "MEDIUM", {"rainfallMm": 38}),
    ("EVT-2026-10479", "CONGESTION_90_PERCENT", "TRAFFIC", "traffic-sensor-WR11", at(13, 2, 17), "MEDIUM", {"occupancy": 90}),
    ("EVT-2026-10480", "ROAD_ACCIDENT", "TRAFFIC", "traffic-camera-23", at(13, 4, 6), "HIGH", {"vehicleCount": 3, "confidence": 0.96}),
    ("EVT-2026-10481", "CITIZEN_ACCIDENT_REPORT", "CITIZEN", "citizen-app", at(13, 5, 11), "HIGH", {"reports": 4}),
    ("EVT-2026-10482", "AMBULANCE_REQUEST", "EMERGENCY", "emergency-dispatch-04", at(13, 6, 2), "CRITICAL", {"unit": "AMB-17", "priority": "P1"}),
]

SERVICE_DATA = [
    ("POLICE-01", "Police Service", "EMERGENCY", ["TRAFFIC", "EMERGENCY", "CITIZEN"]),
    ("AMBULANCE-01", "Ambulance Service", "EMERGENCY", ["EMERGENCY", "TRAFFIC"]),
    ("TRAFFIC-01", "Traffic Control", "TRAFFIC", ["TRAFFIC", "WEATHER"]),
    ("TRANSPORT-01", "Public Transport", "TRANSPORT", ["TRANSPORT", "TRAFFIC", "WEATHER"]),
    ("ALERTS-01", "Citizen Alerts", "CITIZEN", ["TRAFFIC", "WEATHER", "UTILITY", "EMERGENCY"]),
    ("WEATHER-01", "Weather Service", "WEATHER", ["WEATHER"]),
    ("ELECTRICITY-01", "Electricity Department", "UTILITY", ["UTILITY"]),
    ("WATER-01", "Water Department", "UTILITY", ["UTILITY", "WEATHER"]),
    ("DISASTER-01", "Disaster Management", "EMERGENCY", ["WEATHER", "EMERGENCY"]),
    ("MUNICIPAL-01", "Municipal Control", "MUNICIPAL", ["UTILITY", "CITIZEN"]),
    ("FIRE-01", "Fire Service", "EMERGENCY", ["EMERGENCY"]),
    ("AIRPORT-01", "Airport Operations", "TRANSPORT", ["TRAFFIC", "TRANSPORT"]),
]

ROUTES = {
    "INC-401": ["POLICE-01", "AMBULANCE-01", "TRAFFIC-01", "TRANSPORT-01", "ALERTS-01"],
    "INC-398": ["DISASTER-01", "TRAFFIC-01", "TRANSPORT-01", "ALERTS-01"],
    "INC-392": ["ELECTRICITY-01", "MUNICIPAL-01"],
    "INC-389": ["TRANSPORT-01", "ALERTS-01"],
    "INC-382": ["WATER-01", "MUNICIPAL-01", "ALERTS-01"],
    "INC-377": ["TRAFFIC-01"],
}


async def seed() -> None:
    async with SessionLocal() as db:
        if (await db.scalar(select(func.count(User.id)))):
            print("CityPulse seed data already exists; no changes made.")
            return
        if not all((settings.dev_admin_password, settings.dev_operator_password, settings.dev_viewer_password)):
            raise RuntimeError("Set CITYPULSE_ADMIN_PASSWORD, CITYPULSE_OPERATOR_PASSWORD, and CITYPULSE_VIEWER_PASSWORD before seeding development accounts")
        users = [
            User(user_id="USR-ADMIN-01", username="admin", email="admin@citypulse.in", password_hash=hash_password(settings.dev_admin_password), role="ADMIN", is_active=True),
            User(user_id="USR-OP-01", username="operator", email="operator@citypulse.in", password_hash=hash_password(settings.dev_operator_password), role="OPERATOR", is_active=True),
            User(user_id="USR-VIEW-01", username="viewer", email="viewer@citypulse.in", password_hash=hash_password(settings.dev_viewer_password), role="VIEWER", is_active=True),
        ]
        db.add_all(users)
        service_models = {}
        for index, (service_id, name, category, subscriptions) in enumerate(SERVICE_DATA):
            item = Service(service_id=service_id, name=name, category=category, status="OFFLINE" if service_id == "AIRPORT-01" else "ONLINE", subscribed_categories=subscriptions, consumer_lag=None if service_id == "AIRPORT-01" else (index * 3) % 11, delivered_count=1839 - index * 73, pending_count=0 if index < 3 else index % 4, failed_count=index % 3, last_seen=at(14, 40) - timedelta(seconds=index * 3))
            db.add(item); service_models[service_id] = item
        incidents = {}
        for row in INCIDENTS:
            incident_types = {"INC-401": "ROAD_ACCIDENT", "INC-398": "FLOOD", "INC-392": "POWER_OUTAGE", "INC-389": "BUS_DELAY", "INC-382": "WATER_PIPE_FAILURE", "INC-377": "TRAFFIC"}
            contributors = {"INC-401": [
                {"signal": "ROAD_ACCIDENT", "points": 30},
                {"signal": "CONGESTION_HIGH", "points": 20},
                {"signal": "HAZARDOUS_WEATHER", "points": 15},
                {"signal": "AMBULANCE_REQUEST", "points": 25},
                {"signal": "MULTIPLE_CITIZEN_REPORTS", "points": 10},
            ]}
            incident = Incident(incident_id=row[0], title=row[1], description=row[2], severity_score=row[3], severity_level=row[4], status=row[5], latitude=row[6], longitude=row[7], location_name=row[8], first_event_time=row[9], last_event_time=row[10], incident_type=incident_types[row[0]], severity_contributors=contributors.get(row[0], []))
            db.add(incident); incidents[row[0]] = (incident, row[11])
        await db.flush()

        event_number = 10400
        all_events: dict[str, list[Event]] = {}
        for row in INCIDENTS:
            incident_id, _, _, _, level, _, lat, lng, location, first_time, _, count = row
            incident_events = []
            if incident_id == "INC-401":
                definitions = PRIMARY_EVENTS
            else:
                category, types = {
                    "INC-398": ("WEATHER", ["DRAIN_LEVEL_ALERT", "WATER_LEVEL_RISING", "ROAD_WATERLOGGING", "CITIZEN_FLOOD_REPORT"]),
                    "INC-392": ("UTILITY", ["VOLTAGE_DROP", "FEEDER_TRIP", "RESTORATION_CREW_ASSIGNED"]),
                    "INC-389": ("TRANSPORT", ["BUS_DELAY", "ROUTE_BLOCKED", "PASSENGER_CROWDING"]),
                    "INC-382": ("UTILITY", ["PRESSURE_DROP", "PIPE_LEAK", "WATER_SUPPLY_INTERRUPTED"]),
                    "INC-377": ("TRAFFIC", ["SLOW_TRAFFIC", "QUEUE_BUILDUP", "SIGNAL_TIMING_UPDATED"]),
                }[incident_id]
                definitions = []
                for idx in range(count):
                    event_number += 1
                    event_type = types[idx % len(types)]
                    definitions.append((f"EVT-2026-{event_number}", event_type, category, f"{category.lower()}-source-{idx+1:02d}", first_time + timedelta(minutes=idx * 2), level, {"sequence": idx + 1}))
            for event_id, event_type, category, source, event_time, severity, payload in definitions:
                event = Event(event_id=event_id, event_type=event_type, category=category, source=source, event_time=event_time, received_at=event_time + timedelta(seconds=2), latitude=lat, longitude=lng, location_name=location, severity=severity, schema_version=1, correlation_id=incident_id, payload=payload, status="PROCESSED", is_duplicate=False)
                db.add(event); incident_events.append(event)
            all_events[incident_id] = incident_events
        await db.flush()
        for incident_id, event_list in all_events.items():
            for event in event_list:
                db.add(IncidentEvent(incident_id=incidents[incident_id][0].id, event_id=event.id))
        await db.flush()
        sequence = 1
        for incident_id, targets in ROUTES.items():
            incident = incidents[incident_id][0]
            for service_id in targets:
                pending = incident_id == "INC-401" and service_id == "TRANSPORT-01"
                db.add(Delivery(delivery_id=f"DLV-2026-{sequence:05d}", event_id=None, incident_id=incident.id, target_service_id=service_models[service_id].id, status="PENDING" if pending else "DELIVERED", attempt_time=incident.last_event_time + timedelta(seconds=8), delivered_at=None if pending else incident.last_event_time + timedelta(seconds=10), attempt_count=1, error_message=None))
                sequence += 1
        await db.commit()
        print("Seeded CityPulse users, events, incidents, services, relationships, and deliveries.")


if __name__ == "__main__":
    asyncio.run(seed())
