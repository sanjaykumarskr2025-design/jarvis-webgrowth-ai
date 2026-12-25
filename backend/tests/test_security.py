"""Security verification tests: IDOR/tenant isolation, SSRF redirect blocking, JWT, SQLi."""
import asyncio
import httpx
import pytest

from app.core.security import SSRFError, create_access_token, safe_http_request
from tests.conftest import register_and_login


def test_cross_tenant_idor_blocked(client):
    owner = register_and_login(client, "tenant_a@example.com", "Tenant A")
    other = register_and_login(client, "tenant_b@example.com", "Tenant B")
    h_owner = {"Authorization": f"Bearer {owner['access_token']}"}
    h_other = {"Authorization": f"Bearer {other['access_token']}"}

    site = client.post(
        "/api/v1/websites",
        json={"name": "Tenant A Site", "url": "https://example.com", "is_authorized_for_testing": True},
        headers=h_owner,
    ).json()
    site_id = site["id"]

    # Tenant B cannot read, modify, or delete Tenant A's website
    assert client.get(f"/api/v1/websites/{site_id}", headers=h_other).status_code == 404
    assert client.patch(f"/api/v1/websites/{site_id}", json={"name": "Hijacked"}, headers=h_other).status_code == 404
    assert client.delete(f"/api/v1/websites/{site_id}", headers=h_other).status_code == 404

    # Tenant B cannot create automation jobs on Tenant A's website
    assert client.post(
        "/api/v1/automation/jobs",
        json={"website_id": site_id, "name": "Abuse", "scenario": "navigation_check"},
        headers=h_other,
    ).status_code == 404

    # Tenant B cannot view Tenant A's notifications or admin audit logs
    assert client.get("/api/v1/admin/audit-logs", headers=h_other).status_code == 403


def test_invalid_and_wrong_type_jwt_rejected(client):
    # Garbage token
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not.a.jwt"}).status_code == 401
    # Missing auth header
    assert client.get("/api/v1/websites").status_code == 401
    # Refresh token rejected as access token
    auth = register_and_login(client, "tok@example.com")
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {auth['refresh_token']}"},
    ).status_code == 401
    # Token for non-existent user rejected
    ghost = create_access_token("999999", "admin")
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ghost}"}).status_code == 401


def test_sqli_payload_safely_parameterized(client):
    auth = register_and_login(client, "sqli@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    res = client.post(
        "/api/v1/websites",
        json={
            "name": "Test'; DROP TABLE users; --",
            "url": "https://example.org",
            "description": "' OR '1'='1",
            "is_authorized_for_testing": True,
        },
        headers=headers,
    )
    assert res.status_code == 201
    # Database remains intact
    listed = client.get("/api/v1/websites", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_ssrf_redirect_to_private_ip_blocked():
    async def _run():
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest/meta-data/"})

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            with pytest.raises(SSRFError):
                await safe_http_request(client, "GET", "https://example.com", max_redirects=3)

    asyncio.run(_run())
