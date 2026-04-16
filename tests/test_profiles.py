from uuid import UUID

from app.core.exceptions import UpstreamAPIError


def test_create_profile_success(client):
    response = client.post("/api/profiles", json={"name": "ella"})

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["data"]["name"] == "ella"
    assert payload["data"]["age_group"] == "adult"
    assert payload["data"]["country_id"] == "DRC"
    assert payload["data"]["created_at"].endswith("Z")

    created_uuid = UUID(payload["data"]["id"])
    assert created_uuid.version == 7


def test_create_profile_is_idempotent(client):
    first = client.post("/api/profiles", json={"name": "ella"})
    second = client.post("/api/profiles", json={"name": "Ella"})

    assert first.status_code == 201
    assert second.status_code == 200
    second_payload = second.json()
    assert second_payload["status"] == "success"
    assert second_payload["message"] == "Profile already exists"
    assert second_payload["data"]["id"] == first.json()["data"]["id"]


def test_get_single_profile_not_found(client):
    response = client.get("/api/profiles/non-existent-id")

    assert response.status_code == 404
    assert response.json() == {"status": "error", "message": "Profile not found"}


def test_get_all_profiles_with_case_insensitive_filters(client):
    client.post("/api/profiles", json={"name": "emmanuel"})
    client.post("/api/profiles", json={"name": "sarah"})

    response = client.get("/api/profiles?gender=MALE&country_id=ng&age_group=ADULT")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["count"] == 1
    assert payload["data"][0]["name"] == "emmanuel"


def test_delete_profile(client):
    created = client.post("/api/profiles", json={"name": "ella"}).json()["data"]

    response = client.delete(f"/api/profiles/{created['id']}")
    assert response.status_code == 204

    get_response = client.get(f"/api/profiles/{created['id']}")
    assert get_response.status_code == 404


def test_invalid_payload_errors(client):
    missing = client.post("/api/profiles", json={})
    empty = client.post("/api/profiles", json={"name": "   "})
    wrong_type = client.post("/api/profiles", json={"name": 123})

    assert missing.status_code == 400
    assert missing.json() == {"status": "error", "message": "Missing or empty name"}

    assert empty.status_code == 400
    assert empty.json() == {"status": "error", "message": "Missing or empty name"}

    assert wrong_type.status_code == 422
    assert wrong_type.json() == {"status": "error", "message": "Invalid type"}


def test_upstream_error_returns_502_and_does_not_store(client, monkeypatch):
    from app.api.routes.profiles import get_profiles_service
    from app.main import app
    from app.services.classifier import ExternalClassifier
    from app.services.profiles import ProfilesService

    class BrokenClassifier(ExternalClassifier):
        async def classify_name(self, name: str):
            raise UpstreamAPIError("Agify")

    original_override = app.dependency_overrides[get_profiles_service]

    def broken_service_override():
        for svc in original_override():
            yield ProfilesService(db=svc.db, classifier=BrokenClassifier())

    app.dependency_overrides[get_profiles_service] = broken_service_override

    try:
        response = client.post("/api/profiles", json={"name": "mike"})
        assert response.status_code == 502
        assert response.json() == {
            "status": "error",
            "message": "Agify returned an invalid response",
        }

        list_response = client.get("/api/profiles")
        assert list_response.status_code == 200
        assert list_response.json()["count"] == 0
    finally:
        app.dependency_overrides[get_profiles_service] = original_override
