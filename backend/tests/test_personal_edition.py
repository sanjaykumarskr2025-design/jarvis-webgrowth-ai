"""Personal Edition tests: Argon2id hashing, simulations, live monitoring, cancel-all."""
from app.core.security import hash_password, verify_password
from tests.conftest import register_and_login


def test_argon2id_password_hashing():
    h = hash_password("PersonalStrongPass!2026")
    assert h.startswith("$argon2id$")
    assert verify_password("PersonalStrongPass!2026", h) is True
    assert verify_password("WrongPassword", h) is False


def test_simulation_experiment_lifecycle_and_monitoring(client):
    auth = register_and_login(client, "owner_personal@example.com", "Owner")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Check resource limits endpoint
    lim = client.get("/api/v1/simulations/limits", headers=headers)
    assert lim.status_code == 200
    assert lim.json()["max_concurrent"] <= 5

    # Add authorized website
    site = client.post(
        "/api/v1/websites",
        json={"name": "Personal Site", "url": "https://example.com", "is_authorized_for_testing": True},
        headers=headers,
    ).json()

    # Create controlled load_test simulation
    exp = client.post(
        "/api/v1/simulations",
        json={
            "website_id": site["id"],
            "name": "Baseline Load Test",
            "virtual_session_count": 3,
            "concurrent_browsers": 1,
            "test_duration_seconds": 10,
            "request_rate_per_min": 30,
            "page_sequence": ["/"],
        },
        headers=headers,
    )
    assert exp.status_code == 201
    exp_id = exp.json()["id"]
    assert exp.json()["traffic_type"] == "load_test"

    # Monitoring reflects experiment
    mon = client.get("/api/v1/monitoring/status", headers=headers)
    assert mon.status_code == 200
    assert len(mon.json()["simulations"]) == 1

    # Pause & Resume controls
    p = client.post(f"/api/v1/simulations/{exp_id}/control?action=pause", headers=headers)
    assert p.status_code == 200
    assert p.json()["control_state"] == "pause"

    # Cancel all stops queued/paused/running jobs
    ca = client.post("/api/v1/monitoring/cancel-all", headers=headers)
    assert ca.status_code == 200
    assert ca.json()["stopped_simulations"] >= 1
