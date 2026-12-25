"""Pytest fixtures with isolated in-memory SQLite test database."""
import os
import sys

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_jarvis.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-characters-long-123456"
os.environ["ALLOW_PUBLIC_REGISTRATION"] = "true"

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import ensure_default_roles
from app.db.session import SessionLocal, engine
from app.main import create_app

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    ensure_default_roles(db)
    db.close()
    yield


@pytest.fixture()
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c


def register_and_login(client: TestClient, email: str, name: str = "Test User", password: str = "StrongPass123!"):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": password},
    )
    assert res.status_code == 201, res.text
    return res.json()
