"""Authentication, RBAC, and password reset tests."""
from tests.conftest import register_and_login


def test_health_and_security_headers(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"


def test_register_login_refresh_logout(client):
    data = register_and_login(client, "admin@example.com", "Admin Owner")
    assert data["user"]["role"] == "admin"
    access = data["access_token"]
    refresh = data["refresh_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["email"] == "admin@example.com"

    # Duplicate email blocked
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "admin@example.com", "full_name": "Dup", "password": "StrongPass123!"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    # Refresh rotates tokens
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert ref.status_code == 200
    new_refresh = ref.json()["refresh_token"]
    assert new_refresh != refresh

    # Old refresh token revoked
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reuse.status_code == 401

    # Logout revokes new refresh token
    out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {ref.json()['access_token']}"},
    )
    assert out.status_code == 200
    after = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after.status_code == 401


def test_forgot_and_reset_password(client):
    register_and_login(client, "reset@example.com", "Reset User", "OldPass123!")
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"})
    assert forgot.status_code == 200
    token = forgot.json()["dev_reset_token"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewStrongPass456!"},
    )
    assert reset.status_code == 200

    old_login = client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "OldPass123!"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "NewStrongPass456!"})
    assert new_login.status_code == 200


def test_rbac_blocks_regular_user_from_admin(client):
    register_and_login(client, "first@example.com", "First Admin")
    user_data = register_and_login(client, "second@example.com", "Second User")
    assert user_data["user"]["role"] == "user"

    resp = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {user_data['access_token']}"})
    assert resp.status_code == 403
