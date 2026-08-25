from fastapi.testclient import TestClient


def test_list_detail_and_persist_service_status(
    client: TestClient, operator_headers: dict[str, str]
) -> None:
    listing = client.get("/api/services")
    assert listing.status_code == 200
    assert len(listing.json()) == 12

    detail = client.get("/api/services/TRANSPORT-01")
    assert detail.status_code == 200
    original_status = detail.json()["status"]

    try:
        changed = client.patch(
            "/api/services/TRANSPORT-01/status",
            json={"status": "OFFLINE"},
            headers=operator_headers,
        )
        assert changed.status_code == 200
        assert changed.json()["status"] == "OFFLINE"

        persisted = client.get("/api/services/TRANSPORT-01")
        assert persisted.status_code == 200
        assert persisted.json()["status"] == "OFFLINE"
    finally:
        client.patch(
            "/api/services/TRANSPORT-01/status",
            json={"status": original_status},
            headers=operator_headers,
        )
