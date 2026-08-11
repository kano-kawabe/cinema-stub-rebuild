"""Application clock helpers for dates shown and saved in Japan time."""

from datetime import datetime
from zoneinfo import ZoneInfo


JAPAN_TIMEZONE = ZoneInfo("Asia/Tokyo")


def now_in_japan():
    """Return the current timezone-aware datetime in Japan."""

    return datetime.now(JAPAN_TIMEZONE)


def today_in_japan():
    """Return the current calendar date in Japan."""

    return now_in_japan().date()
