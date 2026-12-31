"""Opening hours, written the OpenStreetMap way: "Tu-Sa 12:00-14:00,19:00-22:30; PH off"."""

from datetime import date, datetime, time, timedelta, tzinfo
from functools import lru_cache
from zoneinfo import ZoneInfo

from opening_hours import OpeningHours, State


UTC = ZoneInfo("UTC")  # the library wants a named zone

# The days people said a place is closed: [[first, last], ...], over what the usual hours say.
# With the last years: see habits.py.
# {osm} and {place} are SQL: its OpenStreetMap number and its own id.
_CLOSED = ("ARRAY(SELECT ARRAY[c.first_day, c.last_day] FROM closed_days c WHERE (c.osm_id = {osm} OR c.place_id = {place}) "
           "AND c.last_day >= current_date - 1100 ORDER BY c.first_day) AS closed_days")
CLOSED_PLACE = _CLOSED.format(osm="p.osm_id", place="p.id")
CLOSED_OSM = _CLOSED.format(osm="o.id", place="NULL::uuid")


def _now(at: datetime | None) -> datetime:
    return at.astimezone(UTC) if at else datetime.now(UTC)


@lru_cache(maxsize=4096)
def _parse(text: str, lat: float | None, lon: float | None) -> OpeningHours | None:
    try:
        # The position gives the time zone and the public holidays.
        return OpeningHours(text, coords=(lat, lon)) if lat is not None else OpeningHours(text)
    except Exception:  # people type hours by hand: about 1 in 200 cannot be read
        return None


def _on(day: date, closed) -> bool:
    return any(first <= day <= last for first, last in closed)


def _zone(lat: float, lon: float) -> tzinfo:
    # Intervals come in the place's own time zone. "24/7" answers at once, unlike hours that
    # never close without saying it that way.
    return next(iter(_parse("24/7", lat, lon).intervals(datetime.now(UTC))))[0].tzinfo


def service_day(lat: float | None, lon: float | None, at: datetime | None) -> date:
    """The day there. Until 5 in the morning, the evening before is not over."""
    # Without a position: the phone's own time when it gave it, else France's.
    zone = _zone(lat, lon) if lat is not None else at.tzinfo if at else ZoneInfo("Europe/Paris")
    return (_now(at).astimezone(zone) - timedelta(hours=5)).date()


def is_open(text: str, lat: float | None, lon: float | None, at: datetime | None = None, closed=()) -> bool | None:
    """None when we do not know. Never a guess. `closed`: see CLOSED_PLACE."""
    if closed and _on(service_day(lat, lon, at), closed):
        return False
    if not text or lat is None or not (hours := _parse(text, lat, lon)):
        return None
    state = hours.state(_now(at))
    if isinstance(state, tuple):  # (state, comment)
        state = state[0]
    return {State.OPEN: True, State.CLOSED: False}.get(state)


def week(text: str, lat: float | None, lon: float | None, at: datetime | None = None, closed=()) -> list[dict] | None:
    """The next seven days, holidays included. None when we do not know."""
    if not text or lat is None or not (hours := _parse(text, lat, lon)):
        return None
    zone = _zone(lat, lon)
    today = _now(at).astimezone(zone).date()
    days = []
    for n in range(7):
        begin = datetime.combine(today + timedelta(days=n), time(), zone)
        midnight = datetime.combine(today + timedelta(days=n + 1), time(), zone)
        spans, end = [], begin
        for interval in hours.intervals(begin, midnight):
            opens, closes = interval[0], interval[1]
            if opens < end or not hours.is_open(opens):  # already in the span before
                continue
            # The end of last night's service belongs to the day before.
            if opens == begin and closes < begin + timedelta(hours=12) and hours.is_open(begin - timedelta(minutes=1)):
                continue
            # Not next_change(): on a place that never closes it searches for seconds.
            limit, end = midnight + timedelta(hours=12), opens
            for later in hours.intervals(opens, limit):
                if not hours.is_open(later[0]):
                    break
                end = later[1]
            if end >= limit or end == midnight:
                until = "24:00"
            else:
                until = end.strftime("%H:%M")  # may be after midnight: 19:00-02:00
            spans.append([opens.strftime("%H:%M"), until])
        exceptional = _on(begin.date(), closed)
        days.append({"date": begin.date().isoformat(), "spans": [] if exceptional else spans, "exceptional": exceptional})
    return days
