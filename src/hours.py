"""Opening hours, written the OpenStreetMap way: "Tu-Sa 12:00-14:00,19:00-22:30; PH off"."""

from datetime import datetime, time, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from opening_hours import OpeningHours, State


UTC = ZoneInfo("UTC")  # the library wants a named zone


def _now(at: datetime | None) -> datetime:
    return at.astimezone(UTC) if at else datetime.now(UTC)


@lru_cache(maxsize=4096)
def _parse(text: str, lat: float | None, lon: float | None) -> OpeningHours | None:
    try:
        # The position gives the time zone and the public holidays.
        return OpeningHours(text, coords=(lat, lon)) if lat is not None else OpeningHours(text)
    except Exception:  # people type hours by hand: about 1 in 200 cannot be read
        return None


def is_open(text: str, lat: float | None, lon: float | None, at: datetime | None = None) -> bool | None:
    """None when we do not know. Never a guess."""
    if not text or lat is None or not (hours := _parse(text, lat, lon)):
        return None
    state = hours.state(_now(at))
    if isinstance(state, tuple):  # (state, comment)
        state = state[0]
    return {State.OPEN: True, State.CLOSED: False}.get(state)


def week(text: str, lat: float | None, lon: float | None, at: datetime | None = None) -> list[dict] | None:
    """The next seven days, holidays included. None when we do not know."""
    if not text or lat is None or not (hours := _parse(text, lat, lon)):
        return None
    # Intervals come in the place's own time zone.
    zone = next(iter(hours.intervals(_now(at))))[0].tzinfo
    today = _now(at).astimezone(zone).date()
    days = []
    for n in range(7):
        begin = datetime.combine(today + timedelta(days=n), time(), zone)
        midnight = datetime.combine(today + timedelta(days=n + 1), time(), zone)
        spans = []
        for interval in hours.intervals(begin, midnight):
            opens, closes = interval[0], interval[1]
            if not hours.is_open(opens):
                continue
            # The end of last night's service belongs to the day before.
            if opens == begin and closes < begin + timedelta(hours=12) and hours.is_open(begin - timedelta(minutes=1)):
                continue
            end = hours.next_change(opens)
            if not end or end >= midnight + timedelta(hours=12) or end == midnight:
                until = "24:00"
            else:
                until = end.strftime("%H:%M")  # may be after midnight: 19:00-02:00
            spans.append([opens.strftime("%H:%M"), until])
        days.append({"date": begin.date().isoformat(), "spans": spans})
    return days
