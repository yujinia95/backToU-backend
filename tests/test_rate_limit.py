"""Tests for limiting how often a request can be sent. No database needed."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.core import rate_limit
from app.core.database import get_db
from app.core.rate_limit import (
    RateLimiter,
    login_limiter,
    photo_limiter,
    post_limiter,
    signup_limiter,
)
from app.main import app
from app.repositories.user_repository import UserRepository


@pytest.fixture
def client(monkeypatch):
    """Return a client logged in as user 1, with no database and fresh limits."""
    for limiter in (login_limiter, signup_limiter, post_limiter, photo_limiter):
        monkeypatch.setattr(limiter, "requests", {})

    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_up(limiter: RateLimiter, key: str) -> None:
    """Send as many requests as the limiter allows for this key."""
    for _ in range(limiter.limit):
        assert limiter.hit(key) == 0


def test_requests_are_blocked_until_the_window_passes(monkeypatch):
    now = 1000.0
    monkeypatch.setattr(rate_limit, "monotonic", lambda: now)
    limiter = RateLimiter(limit=2, window_seconds=60)

    use_up(limiter, "ana")
    assert limiter.hit("ana") == 60
    assert limiter.hit("ben") == 0  # Other people are not affected.

    now += 60
    assert limiter.hit("ana") == 0


def test_old_keys_are_forgotten(monkeypatch):
    now = 1000.0
    monkeypatch.setattr(rate_limit, "monotonic", lambda: now)
    limiter = RateLimiter(limit=2, window_seconds=60)

    limiter.hit("ana")
    now += 61
    limiter.hit("ben")

    assert list(limiter.requests) == ["ben"]


def test_sixth_login_in_a_minute_returns_429(client, monkeypatch):
    # Pretend the database has no user with this email.
    monkeypatch.setattr(UserRepository, "get_by_email", lambda self, email: None)

    def log_in(email: str, forwarded_for: str):
        return client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "any-password"},
            headers={"X-Forwarded-For": forwarded_for},
        )

    for _ in range(5):
        assert log_in("ana@example.com", "203.0.113.1").status_code == 401

    blocked = log_in("ana@example.com", "203.0.113.1")
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0

    # A made-up address in front does not get around the limit.
    assert log_in("ana@example.com", "198.51.100.9, 203.0.113.1").status_code == 429

    # Another email, or another visitor, can still try.
    assert log_in("ben@example.com", "203.0.113.1").status_code == 401
    assert log_in("ana@example.com", "203.0.113.2").status_code == 401


def test_signup_over_the_limit_returns_429(client):
    use_up(signup_limiter, "203.0.113.1")

    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "ana@example.com",
            "first_name": "Ana",
            "last_name": "Finder",
            "password": "12345678",
        },
        headers={"X-Forwarded-For": "203.0.113.1"},
    )

    assert response.status_code == 429


def test_post_over_the_limit_returns_429(client):
    use_up(post_limiter, "1")

    response = client.post(
        "/api/v1/items",
        json={
            "type": "lost",
            "date": "2026-01-05",
            "title": "Black wallet",
            "category": "Accessories",
            "colors": ["black"],
            "location": "Library",
        },
    )

    assert response.status_code == 429


def test_photo_over_the_limit_returns_429(client):
    use_up(photo_limiter, "1")

    response = client.put(
        "/api/v1/items/1/photo",
        files={"photo": ("wallet.jpg", b"any bytes", "image/jpeg")},
    )

    assert response.status_code == 429
