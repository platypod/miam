"""When a place may close again: the same time of the year as before. Always "maybe", never "closed"."""

from datetime import date, timedelta

YEARS = 3  # what is older says little
FIXED = 3  # up to this many days, a date (25 December); longer, whole weeks of holidays
LONGEST = 60  # works, or a change of owner: not a habit


def _next(first: date, last: date, years: int) -> tuple[date, date]:
    try:
        begin = first.replace(year=first.year + years)
    except ValueError:  # 29 February
        begin = date(first.year + years, 2, 28)
    length = last - first
    if length.days >= FIXED:  # holidays start on the same day of the week
        begin += timedelta(days=(first.weekday() - begin.weekday() + 3) % 7 - 3)
    return begin, begin + length


def _near(a: tuple[date, date], b: tuple[date, date], margin: int) -> bool:
    return a[0] <= b[1] + timedelta(days=margin) and b[0] <= a[1] + timedelta(days=margin)


def guesses(closed, today: date) -> list[dict]:
    """The closures to expect within a year of `today`: [{first_day, last_day, years}]. `years`: when it was seen."""
    spans: list[tuple[date, date]] = []
    for first, last in sorted((first, last) for first, last in closed):
        if spans and first <= spans[-1][1]:  # told twice, with other dates
            spans[-1] = (spans[-1][0], max(last, spans[-1][1]))
        else:
            spans.append((first, last))
    years: dict[tuple[date, date], set[int]] = {span: {span[0].year} for span in spans}
    found = []
    for span in spans:
        length = (span[1] - span[0]).days
        if length >= LONGEST:
            continue
        for n in range(1, YEARS + 1):
            again = _next(*span, n)
            # Its dates that year are known: from there, that one speaks for both.
            if after := next((s for s in spans if s > span and _near(s, again, 21 if length >= FIXED else 2)), None):
                years[after] |= years[span]
                break
            if again[1] >= today and again[0] <= today + timedelta(days=365):
                found.append({"first_day": again[0], "last_day": again[1], "years": sorted(years[span])})
                break  # the next time is enough
    return sorted(found, key=lambda g: g["first_day"])


def maybe(closed, day: date) -> list[int]:
    """The years it was closed around that day. Empty when there is no reason to doubt."""
    return next((g["years"] for g in guesses(closed, day) if g["first_day"] <= day <= g["last_day"]), []) if closed else []
