"""Tests for password hashing and login tokens. No database needed."""

import pytest

from app.core.config import settings
from app.core.security import (
    create_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.exceptions.user import InvalidUserTokenError


def test_correct_password_passes_and_wrong_password_fails():
    hashed = hash_password("correct-password")

    assert verify_password("correct-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_token_returns_the_same_user_id():
    assert verify_token(create_token(42)) == 42


def test_tampered_token_is_rejected():
    # Keep user 1's signature, but swap in user 2's payload.
    header, _, signature = create_token(1).split(".")
    other_payload = create_token(2).split(".")[1]
    tampered = f"{header}.{other_payload}.{signature}"

    with pytest.raises(InvalidUserTokenError):
        verify_token(tampered)


def test_expired_token_is_rejected(monkeypatch):
    # Create a token that expired one minute ago.
    monkeypatch.setattr(settings, "jwt_expire_minutes", -1)
    expired = create_token(1)

    with pytest.raises(InvalidUserTokenError):
        verify_token(expired)


def test_malformed_token_is_rejected():
    with pytest.raises(InvalidUserTokenError):
        verify_token("not-a-token")