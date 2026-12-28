"""Tests for when the API answers 401. No database needed."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_token, hash_password
from app.main import app
from app.repositories.user_repository import UserRepository


@pytest.fixture
def client():
    """Return a client for calling the API without a database connection."""
    app.dependency_overrides[get_db] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def log_in(client: TestClient, password: str):
    """Send a login request with the given password."""
    return client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": password},
    )


def test_login_with_wrong_password_returns_401(client, monkeypatch):
    # Use a fake user instead of looking one up in the database.
    user = {
        "id": 1,
        "email": "ana@example.com",
        "first_name": "Ana",
        "last_name": "Finder",
        "password_hash": hash_password("correct-password"),
    }
    monkeypatch.setattr(UserRepository, "get_by_email", lambda self, email: user)

    assert log_in(client, "correct-password").status_code == 200
    assert log_in(client, "wrong-password").status_code == 401


def test_login_with_unknown_email_returns_401(client, monkeypatch):
    # Pretend the database has no user with this email.
    monkeypatch.setattr(UserRepository, "get_by_email", lambda self, email: None)

    assert log_in(client, "any-password").status_code == 401


def test_request_with_expired_token_returns_401(client, monkeypatch):
    # Create a token that expired one minute ago.
    monkeypatch.setattr(settings, "jwt_expire_minutes", -1)
    headers = {"Authorization": f"Bearer {create_token(1)}"}

    response = client.get("/api/v1/users/matches", headers=headers)

    assert response.status_code == 401
