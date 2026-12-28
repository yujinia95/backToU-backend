"""Time helpers. BackToU serves Vancouver, so "today" always means today there."""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

APP_TIME_ZONE = ZoneInfo("America/Vancouver")


def now_utc() -> datetime:
    """Return the current moment with its time zone attached."""
    return datetime.now(timezone.utc)


def today_in_vancouver() -> date:
    """Return today's date in Vancouver, whatever time zone the server runs in."""
    return datetime.now(APP_TIME_ZONE).date()
