from fastapi.testclient import TestClient


def test_list_and_get_incident_with_ordered_events(client: TestClient) -> None:
    listing = client.get("/api/incidents", params={"page": 1, "pageSize": 3})
    assert listing.status_code == 200
    body = listing.json()
    assert body["total"] >= 6
    assert len(body["items"]) == 3

    detail = client.get("/api/incidents/INC-401")
    assert detail.status_code == 200
    incident = detail.json()
    assert incident["title"] == "Major Road Accident"
    assert incident["severityLevel"] == "CRITICAL"
    assert len(incident["events"]) == 5
    event_times = [item["eventTime"] for item in incident["events"]]
    assert event_times == sorted(event_times)
    assert incident["incidentType"] == "ROAD_ACCIDENT"
    assert len(incident["deliveries"]) == 5
    assert sum(item["score"] for item in incident["severityContributors"]) == 100

    timeline = client.get("/api/incidents/INC-401/timeline")
    severity = client.get("/api/incidents/INC-401/severity")
    deliveries = client.get("/api/incidents/INC-401/deliveries")
    assert timeline.status_code == severity.status_code == deliveries.status_code == 200
    assert severity.json()["level"] == "CRITICAL"


def test_dashboard_and_metrics_are_database_backed(client: TestClient) -> None:
    dashboard = client.get("/api/dashboard/summary")
    assert dashboard.status_code == 200
    summary = dashboard.json()
    assert summary["activeIncidents"] >= 1
    assert summary["totalServices"] == 12
    assert summary["onlineServices"] == 11

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["eventActivity"]
    assert metrics.json()["eventCategories"]["traffic"] >= 1


def test_replay_and_provenance_use_persisted_records(client: TestClient) -> None:
    replay = client.get("/api/replay/incidents/INC-401")
    assert replay.status_code == 200
    assert len(replay.json()["events"]) == 5

    provenance = client.get("/api/events/EVT-2026-10480/provenance")
    assert provenance.status_code == 200
    components = [step["component"] for step in provenance.json()["steps"]]
    assert "PostgreSQL" in components
    assert all("Kafka" not in component for component in components)
