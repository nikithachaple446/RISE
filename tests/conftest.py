import os
import shutil
import tempfile
from pathlib import Path

from sqlalchemy.engine import URL

_TEST_ROOT = Path(tempfile.mkdtemp(prefix="rise-pytest-"))
_TEST_DB = _TEST_ROOT / "rise-tests.sqlite"
os.environ["APP_ENV"] = "development"
os.environ["SECRET_KEY"] = "test-only-secret-key-that-is-not-used-outside-tests"
os.environ["DATABASE_URL"] = URL.create(
    "sqlite", database=str(_TEST_DB)
).render_as_string(hide_password=False)
os.environ["CORS_ORIGINS"] = "http://testserver"

import pytest
from fastapi.testclient import TestClient

from backend.app.database import Base, SessionLocal, engine
from backend.app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    shutil.rmtree(_TEST_ROOT, ignore_errors=True)


def register(client: TestClient, email: str, level: str = "ssc") -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": email,
            "password": "long-test-password",
            "confirm_password": "long-test-password",
            "education_level": level,
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
