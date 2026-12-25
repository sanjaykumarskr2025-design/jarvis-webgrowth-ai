"""Website CRUD, SSRF protection, traffic integrity, analytics, and AI tests."""
from tests.conftest import register_and_login


def test_ssrf_urls_blocked(client):
    auth = register_and_login(client, "owner@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    for bad_url in [
        "http://localhost:8000",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/",
        "ftp://example.com",
        "file:///etc/passwd",
        "http://user:pass@example.com",
    ]:
        res = client.post(
            "/api/v1/websites",
            json={"name": "Bad", "url": bad_url, "is_authorized_for_testing": True},
            headers=headers,
        )
        assert res.status_code == 400, f"Expected 400 for {bad_url}, got {res.status_code}: {res.text}"


def test_website_crud_and_authorization_guard_for_automation(client):
    auth = register_and_login(client, "site@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    site_res = client.post(
        "/api/v1/websites",
        json={"name": "Example Site", "url": "https://example.com", "is_authorized_for_testing": False},
        headers=headers,
    )
    assert site_res.status_code == 201
    site_id = site_res.json()["id"]

    # Unauthorized website cannot have automation job created
    blocked_job = client.post(
        "/api/v1/automation/jobs",
        json={"website_id": site_id, "name": "Nav Check", "scenario": "navigation_check"},
        headers=headers,
    )
    assert blocked_job.status_code == 403

    # Authorize website and create job
    upd = client.patch(
        f"/api/v1/websites/{site_id}",
        json={"is_authorized_for_testing": True},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["is_authorized_for_testing"] is True

    job_res = client.post(
        "/api/v1/automation/jobs",
        json={"website_id": site_id, "name": "Nav Check", "scenario": "navigation_check"},
        headers=headers,
    )
    assert job_res.status_code == 201
    assert job_res.json()["website_domain"] == "example.com"


def test_traffic_integrity_separation_and_analytics_csv(client):
    auth = register_and_login(client, "traffic@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    site = client.post(
        "/api/v1/websites",
        json={"name": "Growth Site", "url": "https://example.org", "is_authorized_for_testing": True},
        headers=headers,
    ).json()
    key = site["tracking_key"]

    # Genuine human-like organic event
    ev1 = client.post(
        "/api/v1/traffic/ingest",
        json={
            "tracking_key": key,
            "session_id": "sess-human-1",
            "source_channel": "organic",
            "landing_page": "/pricing",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0",
            "device_category": "desktop",
            "duration_seconds": 140.0,
            "pages_viewed": 4,
            "is_conversion": True,
            "conversion_event": "signup",
            "request_rate_per_min": 2.0,
        },
    )
    assert ev1.status_code == 201
    assert ev1.json()["is_test_traffic"] is False
    assert ev1.json()["classification"]["label"] == "likely_human"

    # Automated test bot event MUST be separated
    ev2 = client.post(
        "/api/v1/traffic/ingest",
        json={
            "tracking_key": key,
            "session_id": "sess-bot-1",
            "source_channel": "direct",
            "landing_page": "/",
            "user_agent": "JARVIS-WebGrowth-TestBot/1.0 (+authorized-testing)",
            "device_category": "desktop",
            "duration_seconds": 1.2,
            "pages_viewed": 1,
            "request_rate_per_min": 1.0,
        },
    )
    assert ev2.status_code == 201
    assert ev2.json()["is_test_traffic"] is True
    assert ev2.json()["classification"]["label"] == "known_test_bot"

    # Dashboard strictly separates genuine from test events
    dash = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert dash["metrics"]["total_genuine_visitors"] == 1
    assert dash["metrics"]["organic_traffic"] == 1
    assert dash["metrics"]["conversions"] == 1
    assert dash["metrics"]["automated_test_events"] == 1

    # Analytics CSV export works
    csv_res = client.get("/api/v1/analytics/export/csv", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "is_test_traffic" in csv_res.text


def test_ai_assistant_local_analyst_and_audit_logs(client):
    auth = register_and_login(client, "ai@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    status_res = client.get("/api/v1/ai/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["local_analyst_available"] is True

    chat_res = client.post(
        "/api/v1/ai/chat",
        json={"message": "Give me an SEO growth plan", "provider": "local_analyst"},
        headers=headers,
    )
    assert chat_res.status_code == 200
    msgs = chat_res.json()["messages"]
    assert len(msgs) == 2
    assert msgs[1]["provider_used"] == "local_analyst"
    assert "SEO" in msgs[1]["content"]

    logs = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert logs.status_code == 200
    assert any(l["action"] == "auth.register" for l in logs.json())
