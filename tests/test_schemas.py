"""Tests for the rules on item posts and signups. No database needed."""

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.core.clock import today_in_vancouver
from app.schemas.item import ItemPostRequest
from app.schemas.user import UserCreate


def make_item(**changes) -> ItemPostRequest:
    """Return a valid item post, with the given fields changed."""
    fields = {
        "type": "lost",
        "date": date(2026, 1, 5),
        "title": "Black wallet",
        "category": "Accessories",
        "colors": ["black"],
        "location": "Library",
    }
    return ItemPostRequest(**(fields | changes))


def make_user(**changes) -> UserCreate:
    """Return a valid signup, with the given fields changed."""
    fields = {
        "email": "ana@example.com",
        "first_name": "Ana",
        "last_name": "Finder",
        "password": "12345678",
    }
    return UserCreate(**(fields | changes))


def test_future_date_is_rejected():
    today = today_in_vancouver()

    assert make_item(date=today).date == today
    with pytest.raises(ValidationError, match="date cannot be in the future"):
        make_item(date=today + timedelta(days=1))


def test_end_date_on_or_before_the_start_date_is_rejected():
    start = date(2026, 1, 5)
    next_day = date(2026, 1, 6)

    assert make_item(date=start, end_date=next_day).end_date == next_day
    for end_date in (start, date(2026, 1, 4)):
        with pytest.raises(ValidationError, match="end_date cannot be same or before"):
            make_item(date=start, end_date=end_date)


def test_email_is_changed_to_lowercase():
    assert make_user(email="Ana@Example.COM").email == "ana@example.com"


def test_password_under_8_characters_is_rejected():
    assert make_user(password="12345678").password == "12345678"
    with pytest.raises(ValidationError, match="at least 8 characters"):
        make_user(password="1234567")


def test_title_with_only_spaces_is_rejected():
    with pytest.raises(ValidationError, match="at least 1 character"):
        make_item(title="   ")
