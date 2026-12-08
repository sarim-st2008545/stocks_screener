"""NYSE trading calendar (full-day holidays). Regular session 9:30-16:00 ET is unchanged by Nasdaq/NYSE 23/5
extended trading (launched Dec 2026); Orbit uses only regular-session daily bars."""
from __future__ import annotations
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def _easter(y: int) -> date:
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451; month = (h + l - 7 * m + 114) // 31; day = ((h + l - 7 * m + 114) % 31) + 1
    return date(y, month, day)


def _nth_weekday(y, m, weekday, n):
    d = date(y, m, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(y, m, weekday):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date | None:
    if d.weekday() == 5:      # Saturday -> Friday
        return d - timedelta(days=1)
    if d.weekday() == 6:      # Sunday -> Monday
        return d + timedelta(days=1)
    return d


@lru_cache(None)
def holidays(y: int) -> frozenset[date]:
    h = set()
    ny = date(y, 1, 1)
    if ny.weekday() == 6:
        h.add(date(y, 1, 2))
    elif ny.weekday() != 5:   # NYSE does not close the Friday before a Saturday New Year
        h.add(ny)
    h.add(_nth_weekday(y, 1, 0, 3))            # Martin Luther King Jr. Day
    h.add(_nth_weekday(y, 2, 0, 3))            # Presidents' Day
    h.add(_easter(y) - timedelta(days=2))      # Good Friday
    h.add(_last_weekday(y, 5, 0))              # Memorial Day
    if y >= 2022:
        h.add(_observed(date(y, 6, 19)))       # Juneteenth
    h.add(_observed(date(y, 7, 4)))            # Independence Day
    h.add(_nth_weekday(y, 9, 0, 1))            # Labor Day
    h.add(_nth_weekday(y, 11, 3, 4))           # Thanksgiving
    h.add(_observed(date(y, 12, 25)))          # Christmas
    return frozenset(h)


def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year)


def next_trading_day(d: date) -> date:
    n = d + timedelta(days=1)
    while not is_trading_day(n):
        n += timedelta(days=1)
    return n


def is_last_trading_day_of_month(d: date) -> bool:
    return next_trading_day(d).month != d.month


def session_closed(d: date, now: datetime | None = None, settle_minutes: int = 20) -> bool:
    """True once the regular session of day d has closed (16:00 ET) plus a settle buffer for final prints."""
    now = now or datetime.now(ET)
    close = datetime(d.year, d.month, d.day, 16, settle_minutes, tzinfo=ET)
    return now.astimezone(ET) >= close
