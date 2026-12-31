"""Opening hours, written the OpenStreetMap way: "Tu-Sa 12:00-14:00,19:00-22:30; PH off"."""

from datetime import date, datetime, time, timedelta, tzinfo
from functools import lru_cache
from zoneinfo import ZoneInfo

from opening_hours import OpeningHours, State


UTC = ZoneInfo("UTC")  # the library wants a named zone

# What a place's hours depend on, besides `opening_hours`. {osm}, {place} and {url} are SQL: its
# OpenStreetMap number, its own id, its website.
# closed_days: [[first, last], ...] typed in by people or given as data by its website, with the
#   last years (see habits.py). They win over the usual hours.
# announced: the same, read in a sentence of its website: told, never counted as closed.
# site: [usual hours, special days] according to its website (see sites.py).
_WANTED = """
    ARRAY(SELECT ARRAY[x.first_day, x.last_day] FROM (
        SELECT c.first_day, c.last_day FROM closed_days c WHERE c.osm_id = {osm} OR c.place_id = {place}
        UNION SELECT n.first_day, n.last_day FROM site_notice n WHERE n.url = {url} AND n.sure AND NOT n.dismissed) x
        WHERE x.last_day >= current_date - 1100 ORDER BY 1) AS closed_days,
    ARRAY(SELECT ARRAY[n.first_day, n.last_day] FROM site_notice n
        WHERE n.url = {url} AND NOT n.sure AND NOT n.dismissed AND n.last_day >= current_date - 1) AS announced,
    (SELECT ARRAY[s.hours, s.special] FROM site s WHERE s.url = {url} AND s.read_at > now() - interval '60 days') AS site"""
WANTED_PLACE = _WANTED.format(osm="p.osm_id", place="p.id", url="place_site(p.website, p.osm_id)")
WANTED_OSM = _WANTED.format(osm="o.id", place="NULL::uuid", url="o.website")


def with_site(text: str, site) -> str:
    """The hours we have, else those of its website, and its special days over them."""
    usual, special = site or ("", "")
    text = text or usual
    return f"{text}; {special}" if text and special else text


def _now(at: datetime | None) -> datetime:
    return at.astimezone(UTC) if at else datetime.now(UTC)


@lru_cache(maxsize=4096)
def _parse(text: str, lat: float | None, lon: float | None) -> OpeningHours | None:
    try:
        # The position gives the time zone and the public holidays.
        return OpeningHours(text, coords=(lat, lon)) if lat is not None else OpeningHours(text)
    except Exception:  # people type hours by hand: about 1 in 200 cannot be read
        return None


def covers(day: date, closed) -> bool:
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
    """None when we do not know. Never a guess. `closed`: see WANTED_PLACE."""
    if closed and covers(service_day(lat, lon, at), closed):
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
        exceptional = covers(begin.date(), closed)
        days.append({"date": begin.date().isoformat(), "spans": [] if exceptional else spans, "exceptional": exceptional})
    return days
