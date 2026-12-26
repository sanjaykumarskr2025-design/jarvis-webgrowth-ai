"""Audit & deployment readiness tests: /health/db, URL normalization, no secret leakage."""
from app.db.session import normalize_database_url


def test_health_db_endpoint_no_secrets(client):
    res = client.get("/health/db")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "dialect" in body
    assert "persistent" in body
    assert "password" not in str(body).lower()
    assert "secret" not in str(body).lower()


def test_database_url_normalization():
    assert normalize_database_url('postgres://u:p@host:5432/db') == 'postgresql+psycopg2://u:p@host:5432/db'
    assert normalize_database_url('postgresql://u:p@host:5432/db') == 'postgresql+psycopg2://u:p@host:5432/db'
    assert normalize_database_url('  "DATABASE_URL=postgresql://u:p@host:5432/db"  ') == 'postgresql+psycopg2://u:p@host:5432/db'
    assert normalize_database_url('sqlite:///./local.db') == 'sqlite:///./local.db'
