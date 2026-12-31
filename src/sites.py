"""What a restaurant says on its own website: usual hours, special days, closures.

Plain rules, no outside service. `read` works on pages already downloaded, so that it can be
tested and measured. What it is not sure of is left out, or marked to be confirmed.
"""

import calendar
import html
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit

import names

DAYS = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
QUOTE = 240
# Anyone can write a page made to keep us busy.
MAX_PAGE, MAX_TEXT, MAX_LINE = 1_500_000, 60_000, 1_500


@dataclass(frozen=True)
class Notice:
    first_day: date
    last_day: date
    quote: str
    sure: bool  # given as data, with its year. Otherwise a sentence we read: to be confirmed


@dataclass
class Reading:
    hours: str = ""  # usual hours, the OpenStreetMap way
    special: str = ""  # "2027 Jan 01 18:00-22:00": days open at other hours
    notices: list[Notice] = field(default_factory=list)


# ------------------------------------------------------------- text of a page

_DROP = re.compile(r"(?is)<(script|style|noscript|template|svg|head)\b.*?</\1\s*>|<!--.*?-->")
_BLOCK = re.compile(r"(?i)<(?:br|/?(?:p|div|li|ul|ol|tr|table|h\d|section|article|header|footer|main|nav|dt|dd|dl|form|button|option))\b[^>]*>")


def text(page: str) -> str:
    page = _BLOCK.sub("\n", _DROP.sub(" ", page))
    page = html.unescape(re.sub(r"<[^>]{0,2000}>", " ", page))
    page = re.sub(r"[\u00a0\u202f\u2009\t\r ]+", " ", re.sub(r"[\u200b-\u200f\ufeff\u00ad]", "", page))
    return re.sub(r" ?\n[\n ]*", "\n", page).strip()


def _plain(s: str) -> str:
    """Same length as `s`, so that a place found here can be quoted from there."""
    out = "".join(p if len(p := names.plain(c)) == 1 else c.lower() if len(c.lower()) == 1 else " " for c in s) if s else ""
    return re.sub(r"[–—−‑]", "-", out).replace("’", "'")


# -------------------------------------------------------------------- times

_TIME = r"(?:[01]?\d|2[0-4])\s?(?:h(?:eures?)?(?:\s?[0-5]\d(?!\s?[h:]|\d))?|:\s?[0-5]\d)(?!\d)"
_SPAN = re.compile(rf"({_TIME}|midi|(?<![\d:/.])\d{{1,2}}(?=\s*(?:-|a)\s*\d{{1,2}}\s?h))\s*(?:-{{1,3}}|a|jusqu'a|jusque|>|/)\s*({_TIME}|minuit)")
_DAY = r"(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lun|mar|mer|jeu|ven|sam|dim)s?(?![a-z])\.?"
# Hours of something else than the restaurant.
_OTHER = re.compile(r"reception|accueil|boutique|epicerie|happy|petit.?dejeuner|brunch|telephon|reservation|livraison|standard|bureau|secretariat|mairie|concert|cours |atelier")
_BETWEEN = re.compile(r"(?:[^a-z0-9]|\b(?:et|puis|de|du|des|le|la|au|a|soir|midi|diner|dejeuner|apres-midi|service|cuisine|ensuite|h)\b)*")
CONFLICT = "?"  # hours are written there, and we cannot tell which are right
_DAY_AT = {"lu": 0, "ma": 1, "me": 2, "je": 3, "ve": 4, "sa": 5, "di": 6}
_ALL = r"(?:tous les jours|7\s?j(?:ours)?\s?(?:/|sur)\s?7)"
_DAYSPEC = re.compile(rf"(?<![a-z])(?:{_ALL}|{_DAY}(?:\s*(?:midi|soir))?(?:\s*(?:,|/|&|\+|-|au|a|et|et le|et du|puis)\s*(?:le\s+|les\s+)?{_DAY})*)")


def _clock(s: str) -> int | None:
    if s in ("midi", "minuit"):
        return 720 if s == "midi" else 1440
    hour, minute = re.match(r"(\d+)\D*(\d*)", s).groups()
    n = int(hour) * 60 + int(minute or 0)
    return n if n <= 1440 else None


def _spans(s: str) -> list[tuple[int, int]] | None:
    """None: something there makes no sense."""
    out = []
    for a, b in _SPAN.findall(s):
        begin, end = _clock(a), _clock(b)
        if begin is None or end is None:
            return None
        if end <= begin:
            end += 1440
        if end - begin > 18 * 60 or end - begin < 45 or begin == end:
            return None
        out.append((begin, end))
    return out


def _write(spans: Iterable[tuple[int, int]]) -> str:
    # 26:00 is how OpenStreetMap writes two in the morning, but 02:00 reads the same.
    def at(n: int) -> str:
        return "24:00" if n == 1440 else f"{n % 1440 // 60:02d}:{n % 60:02d}"
    return ",".join(f"{at(a)}-{at(b)}" for a, b in sorted(spans))


def _days(s: str) -> set[int]:
    if re.match(_ALL, s):
        return set(range(7))
    found, last, end = set(), None, 0
    for m in re.finditer(rf"(?<![a-z]){_DAY}", s):
        day = _DAY_AT[m[0][:2]]
        if last is not None and re.fullmatch(r"\s*(?:midi|soir)?\s*(?:-|au|a)\s*(?:le\s+)?", s[end:m.start()]):
            while last != day:
                last = (last + 1) % 7
                found.add(last)
        found.add(day)
        last, end = day, m.end()
    return found


def _merge(week: dict[int, set[tuple[int, int]]], told_shut: bool = False) -> str:
    """Seven days as OpenStreetMap writes them. CONFLICT when they contradict one another."""
    for spans in week.values():
        ordered = sorted(spans)
        if any(b[0] < a[1] for a, b in zip(ordered, ordered[1:])) or len(ordered) > 3:
            return CONFLICT
        if len(ordered) > 1 and sum(b - a for a, b in ordered) > 16 * 60:  # morning and evening mixed up
            return CONFLICT
    # Days left out are closed days, unless the page names its closed days: then something was missed.
    if len(week) < (7 if told_shut else 5) or not any(week.values()):
        return ""
    groups: list[tuple[list[int], str]] = []
    for day in range(7):
        spans = _write(week.get(day, ()))
        if groups and groups[-1][1] == spans:
            groups[-1][0].append(day)
        else:
            groups.append(([day], spans))
    return "; ".join(f"{DAYS[d[0]]}{'-' + DAYS[d[-1]] if len(d) > 1 else ''} {s or 'off'}" for d, s in groups)


_CLOSED = r"ferme(?:e|s|es|ture)?(?![a-z])"


def hours_in_text(page: str) -> str:
    """ "Mar - Sam : 11h-14h, 18h-22h / Dim : fermé". "" when nothing is said, CONFLICT when it is not clear."""
    s = _plain(page).replace("\n", " | ")
    specs = [m for m in _DAYSPEC.finditer(s)]
    week: dict[int, set] = {}
    shut: set[int] = set()
    shut_part: set[tuple[int, str]] = set()  # "fermé le dimanche midi"
    every: set[int] = set()  # days that only "tous les jours" speaks of
    later_until: dict[int, int] = {}  # "vendredi et samedi jusqu'à 00h30"
    for n, m in enumerate(specs):
        days = _days(m[0])
        # Up to the next days named, and not far: what is written after is about something else.
        after = s[m.end():min(specs[n + 1].start() if n + 1 < len(specs) else len(s), m.end() + 110)]
        if re.match(r"\s*\d{1,2}(?:er)?\s+[a-z]{3,}|\s*\d{1,2}[/.]\d{1,2}", after):  # "lundi 3 aout": a date
            continue
        before = s[max(0, m.start() - 34):m.start()]
        first = _SPAN.search(after)
        until = re.match(rf"\s*:?\s*jusqu'a\s+({_TIME}|minuit)", after) or re.search(rf"jusqu'a\s+({_TIME}|minuit)\s*(?:le |les )?$", before)
        if until and (end := _clock(until[1])) is not None:
            later_until |= dict.fromkeys(days, end if end > 720 else end + 1440)
            continue
        part = re.search(r"midi|soir", m[0]) or re.match(r"\s*(?:midi|soir)", after)
        closed = re.match(rf"[\s:|,(\-]*(?:midi|soir)?[\s:|\-]*{_CLOSED}(?!\s*(?:les?|du)\s)", after)
        if (re.search(rf"{_CLOSED}[^|.\d]*$", before) and not (first and first.start() < 12)
                or closed):
            if part:
                shut_part |= {(d, part[0].strip()) for d in _days(m[0][:m[0].find(part[0].strip())] if part[0].strip() in m[0] else m[0])}
            else:
                shut |= days
        elif _OTHER.search(" | ".join(s[max(0, m.start() - 60):m.start()].split(". ")[-1].split(" | ")[-2:])) or _OTHER.search(after[:first.start() if first else 0]):
            continue
        elif re.match(r"[^|]{0,25}(?:a partir de|des) \d", after):  # no end: we would be guessing
            return CONFLICT
        elif first and first.start() <= 40:
            # Only the times that follow one another.
            end, last = first.end(), first
            for later in _SPAN.finditer(after, first.end()):
                if later.start() - last.end() > 30 or not _BETWEEN.fullmatch(after, last.end(), later.start()):
                    break
                end, last = later.end(), later
            spans = _spans(after[first.start():end])
            if spans is None:
                return CONFLICT
            for d in days:
                known = week.setdefault(d, set())
                clash = any(a[0] < b[1] and b[0] < a[1] and a != b for a in known for b in spans)
                if len(days) == 7:
                    if clash or known and d not in every:  # its own hours were given already
                        known.update(() if d not in every else spans)  # twice "tous les jours", with other hours: unclear
                        continue
                    every.add(d)
                elif d in every:
                    every.discard(d)
                    if clash:
                        known.clear()
                known.update(spans)
    for d in shut:
        if week.get(d) and d not in every:
            return CONFLICT
        week[d] = set()
    if any(d in week and any(a < 900 and b > 1140 for a, b in week[d]) for d, _ in shut_part):
        return CONFLICT  # open all day, but not that evening: until when?
    for d, part in shut_part:
        week[d] = {x for x in week.get(d, ()) if (x[0] >= 900) == (part == "midi")}
    for d, end in later_until.items():
        if week.get(d):
            last = max(week[d])
            if abs(end - last[1]) <= 120:
                week[d] = (week[d] - {last}) | {(last[0], end)}
    out = _merge(week, bool(shut))
    if out and re.search(r"ferme\w* [^|.\d]{0,30}jours? feries?", s):
        out += "; PH off"
    return out


# --------------------------------------------------------------- data in a page

_SCHEMA_DAYS = {n.lower(): i for i, n in enumerate(calendar.day_name)} | {d.lower(): i for i, d in enumerate(DAYS)}


def _objects(page: str) -> list[dict]:
    out: list[dict] = []

    def walk(x, depth=0):
        if depth > 12:
            return
        if isinstance(x, dict):
            out.append(x)
            x = list(x.values())
        if isinstance(x, list):
            for y in x:
                walk(y, depth + 1)

    for m in re.finditer(r"""(?is)<script[^>]*type=["']?application/ld\+json["']?[^>]*>(.*?)</script>""", page):
        try:
            walk(json.loads(m[1].strip().rstrip(";"), strict=False))
        except (ValueError, RecursionError):
            continue
    return out


def _list(x) -> list:
    return x if isinstance(x, list) else [] if x is None else [x]


def _hm(x) -> int | None:
    m = re.match(r"(?:.*T)?(\d{1,2}):(\d{2})", str(x or ""))
    return int(m[1]) * 60 + int(m[2]) if m and int(m[1]) < 25 and int(m[2]) < 60 else None


def _iso(x) -> date | None:
    try:
        return date.fromisoformat(str(x)[:10])
    except ValueError:
        return None


def _opens(spec: dict) -> tuple[int, int] | None:
    a, b = _hm(spec.get("opens")), _hm(spec.get("closes"))
    if a is None or b is None or a == b:
        return None
    return a, b if b > a else b + 1440


def _hours_in_data(objects: list[dict]) -> str:
    found = set()
    for o in objects:
        week: dict[int, set] = {}
        for spec in _list(o.get("openingHoursSpecification")):
            if not isinstance(spec, dict) or spec.get("validFrom") or spec.get("validThrough"):
                continue
            for day in _list(spec.get("dayOfWeek")):
                name = str(day.get("name", "") if isinstance(day, dict) else day).rstrip("/").split("/")[-1].lower()
                if name in _SCHEMA_DAYS:
                    span = _opens(spec)
                    week.setdefault(_SCHEMA_DAYS[name], set()).update([span] if span else [])
        for line in _list(o.get("openingHours")):
            for m in re.finditer(r"((?:Mo|Tu|We|Th|Fr|Sa|Su)[\w,\- ]*?)\s+(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", str(line)):
                span = _opens({"opens": m[2], "closes": m[3]})
                for part in re.split(r"[, ]+", m[1].strip()):
                    ends = [DAYS.index(d) for d in part.split("-") if d in DAYS]
                    if not ends or not span:
                        continue
                    day = ends[0]
                    week.setdefault(day, set()).add(span)
                    while day != ends[-1]:
                        day = (day + 1) % 7
                        week.setdefault(day, set()).add(span)
        # The same all day long, every day: what site builders write when nobody filled it in.
        if week and not (len(week) == 7 and all(s <= {(0, 1439), (0, 1440)} for s in week.values())):
            found.add(_merge(week) or CONFLICT)
    # Two restaurants on one site: we cannot tell which is ours.
    return found.pop() if len(found) == 1 else CONFLICT if found else ""


# -------------------------------------------------------------------- dates

_MONTH_AT = {"jan": 1, "fev": 2, "mar": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7, "aou": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_MONTH = r"(?:janv(?:ier)?|fev(?:rier)?|mars|avr(?:il)?|mai|juin|juil(?:let)?|aout|sept(?:embre)?|oct(?:obre)?|nov(?:embre)?|dec(?:embre)?)(?![a-z])\.?"
_ONE = (rf"(?:(?P<w{{0}}>{_DAY})\s+)?(?:(?P<d{{0}}>[0-3]?\d)(?:\s?er(?![a-z]))?\s*(?P<m{{0}}>{_MONTH})?(?:\s*(?P<y{{0}}>20\d\d))?(?!\s?[/.]\s?\d)"
        r"|(?P<n{0}>[0-3]?\d)\s?[/.]\s?(?P<o{0}>[01]?\d)(?:\s?[/.]\s?(?P<z{0}>(?:20)?\d\d))?)(?![\d:h])")
_RANGE = re.compile(r"(?<!\d,)(?<![\d/.:])(?P<open>du |de |des? le |depuis le |entre le )?(?:le )?" + _ONE.format("a")
                    + r"(?:\s*(?:(?:au )?(?:soir|midi|matin)\s*(?=au |jusqu))?(?P<link>au|a|jusqu'au|jusqu'a|-|>|et(?: le)?|&|,(?= )(?: le)?)\s*(?:le )?" + _ONE.format("b") + ")?")
_CUT = re.compile(r"(?i)^(.{0,60}\bdu\s.{0,6}\d.{0,20})\n(?=(?:jusqu['’])?au\s.{0,12}\d)", re.M)  # "du 1er janvier" / "au 14 janvier"
_SHUT = r"ferm(?:es?|ee|ees|eture|etures|ons|erons|era|eront|ent)(?![a-z])|conges?(?![a-z])|relache|closed"
_OPEN = r"(?<!re)(?<!re-)ouvert(?:e|s|es|ure|ures)?(?![a-z])|ouvr(?:e|ons|irons|ira)(?![a-z])|accueill\w+|service"
_BACK = r"rendez-vous|re-?ouv\w+|reprise|reprend\w*|retour|retrouv\w+|rouvr\w+|reouvr\w+|de nouveau"
_WORD = re.compile(rf"(?P<back>{_BACK})|(?P<shut>{_SHUT})|(?P<but>sauf|excepte|a l'exception|hors)(?![a-z])|(?P<open>{_OPEN})")
_NAMED = {"noel": (25, 12), "nouvel an": (1, 1), "jour de l'an": (1, 1), "toussaint": (1, 11), "armistice": (11, 11),
          "fete du travail": (1, 5), "fete nationale": (14, 7), "assomption": (15, 8)}
_NAME = re.compile("(?:le jour de |le jour du |veille de )?(" + "|".join(_NAMED) + ")(?![a-z])")
_PART = re.compile(r"\s*(?:20\d\d)?\s*(?:a partir de \d|a partir d'|des \d|(?:au |le |a |\()?(?:midi|soir|matin|dejeuner|diner|apres-midi)(?![a-z]))")
_ALL_MONTH = re.compile(rf"(?:ferme|fermes|fermee|fermeture|fermeture annuelle|conges|conges annuels)\s?:? (?:en|au mois de|tout le mois de|pendant le mois de) ({_MONTH})(?! ?\d)")
_ABOUT = re.compile(rf"(?<![a-z])(debut|mi|fin)[ -](?:du mois )?(?:de |d')?({_MONTH})")


def _dated(s: str) -> str:
    """ "fin avril" as a day."""
    def day(m: re.Match) -> str:
        month = next(v for n, v in _MONTH_AT.items() if m[2].startswith(n))
        return f"{ {'debut': 1, 'mi': 15}.get(m[1]) or calendar.monthrange(2027, month)[1]} {m[2]}"
    return _ABOUT.sub(day, s)



_DATES_ONLY = re.compile(rf"[^a-z0-9]*(?:(?:du|au|le|les|et|de|a|inclus|jusqu'au|{_DAY}|{_MONTH}|\d+(?:er)?)[^a-z0-9]*)+(?:\([^)]*\))?\W*")


def _one(m: re.Match, k: str) -> tuple | None:
    """(day, month or None, year or None, weekday or None)"""
    if m["n" + k]:
        day, month, year = int(m["n" + k]), int(m["o" + k]), m["z" + k]
        year = int(year) + (2000 if len(year) == 2 else 0) if year else None
    elif m["d" + k]:
        day, name, year = int(m["d" + k]), m["m" + k], int(m["y" + k]) if m["y" + k] else None
        month = next(v for n, v in _MONTH_AT.items() if name.startswith(n)) if name else None
    else:
        return None
    w = m["w" + k]
    return (day, month, year, _DAY_AT[w[:2]] if w else None) if 1 <= day <= 31 and (month is None or 1 <= month <= 12) else None


def _date(day: int, month: int, year: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _period(m: re.Match, today: date) -> tuple[date, date] | None:
    """The days meant. Without a year, the next ones, unless the weekday says it was another year."""
    a, b = _one(m, "a"), _one(m, "b") if m["link"] else None
    if not a:
        return None
    if b and a[1] is None:
        a = (a[0], b[1], a[2] or b[2], a[3])
    if a[1] is None or b and b[1] is None:
        return None
    two = [a, b] if b else [a]
    given = [x[2] for x in two if x[2]]
    for year in ([a[2]] if a[2] else [given[0], given[0] - 1] if given else [today.year - 1, today.year, today.year + 1]):
        first = _date(a[0], a[1], year)
        last = _date(b[0], b[1], b[2] or year) if b else first
        if not first or not last:
            continue
        if last < first and not b[2]:
            last = _date(b[0], b[1], year + 1) or last
        if last < first or (last - first).days > 120:
            continue
        if not given and last < today - timedelta(days=14):
            continue
        if not given and first > today + timedelta(days=200):
            return None  # last October's, never taken down
        if any(x[3] is not None and x[3] != d.weekday() for x, d in zip(two, (first, last))):
            return None if not given else (first, last)
        return first, last
    return None


def closures_in_text(page: str, today: date) -> list[Notice]:
    """Sentences that say when the place is closed. To be confirmed by someone."""
    out: dict[tuple[date, date], Notice] = {}

    def keep(spans: list[tuple[date, date]], sentence: str, at: int) -> None:
        quote = re.sub(r"\s+", " ", sentence).strip(" -:*/")
        if len(quote) > QUOTE:
            at = max(0, at - QUOTE // 2)
            quote = "…" + quote[at:at + QUOTE].strip() + "…"
        for one in spans:
            if one[1] >= today and one[0] <= today + timedelta(days=366):
                out.setdefault(one, Notice(*one, quote, False))

    lines, title = _CUT.sub(r"\1 ", page).split("\n"), ""
    for n, line in enumerate(lines):
        # A title, then its dates: "Fermeture annuelle" / "du 3 au 24 août".
        lead = lines[n - 1] + " " if n and len(lines[n - 1]) < 90 and len(line) < 200 else ""
        plain = _plain(line)
        if not re.search(r"\d", plain):
            title = line if len(line) < 90 and re.search(_SHUT, plain) and not re.search(_OPEN, plain) else ""
        elif title and len(plain) < 90 and _DATES_ONLY.fullmatch(plain):
            lead = title + " "
        elif len(line) > 90:
            title = ""
        whole = lead + line
        for sentence in re.finditer(r"(?:[^.!?;•]|\.(?=\d)|(?<=[a-zA-Z]{3})\.(?= ?\d))+", whole):
            if sentence.end() <= len(lead):
                continue
            s = _dated(_plain(sentence[0]))
            words = list(_WORD.finditer(s))
            if not any(w["shut"] for w in words):
                continue
            for m in _RANGE.finditer(s):
                if not (m["ma"] or m["oa"] or m["mb"] or m["ob"]) or _PART.match(s, m.end()) or sentence.start() + m.end() <= len(lead):
                    continue
                span = _period(m, today)
                if not span:
                    continue
                before = [w for w in words if w.end() <= m.start()]
                after = [w for w in words if w.start() >= m.end()]
                word = before[-1] if before else after[0] if after else None
                if not word:
                    continue
                kind = word.lastgroup
                if kind == "back":
                    if not m["link"] and today < span[0] <= today + timedelta(days=200) and any(w["shut"] for w in words):
                        keep([(today, span[0] - timedelta(days=1))], sentence[0], m.start())
                    continue
                if kind == "but":  # "ouvert tous les jours sauf le 25 décembre"
                    kind = "shut" if len(before) > 1 and before[-2].lastgroup == "open" else "open"
                until = re.search(r"(?:jusqu['\s]?au|jusqu['\s]?a|jusque)\s*(?:le |au |la )?$", s[:m.start()])
                if kind != "shut" or m["link"] and m["link"].startswith((",", "et", "&")) and (span[1] - span[0]).days > 1:
                    if kind != "shut":
                        continue
                    # "les 24 décembre et 1er janvier": two days, not eight.
                    spans = [(span[0], span[0]), (span[1], span[1])]
                elif until and not m["link"]:
                    spans = [(min(today, span[0]), span[0])]
                else:
                    spans = [span]
                keep(spans, sentence[0], m.start())
            # "Le restaurant est fermé en janvier"
            for m in _ALL_MONTH.finditer(s):
                month = next(v for n, v in _MONTH_AT.items() if m[1].startswith(n))
                year = today.year + (month < today.month)
                first, last = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
                if first <= today + timedelta(days=60):
                    keep([(first, last)], sentence[0], m.start())
            # "Fermé à Noël et au Nouvel An"
            for m in _NAME.finditer(s):
                word = next((w for w in reversed(words) if w.end() <= m.start()), None)
                if (not word or word.lastgroup != "shut" or m.start() - word.end() > 60 or m[0].startswith("veille") or _PART.match(s, m.end())
                        or re.search(r"\d", s) or re.search(r"menu|vacances de$", s[:m.start()].strip())):
                    continue
                day, month = _NAMED[m[1]]
                nearest = min((date(y, month, day) for y in (today.year, today.year + 1)), key=lambda d: (d < today, d))
                if nearest <= today + timedelta(days=60):  # said now, about the next one
                    keep([(nearest, nearest)], sentence[0], m.start())
        # "En congés" / "Bonnes fêtes" / "Reprise le 19 janvier"
        near = _plain(" / ".join(lines[max(0, n - 3):n + 1]))
        back = re.search(rf"(?:{_BACK})[^\d/]{{0,25}}(?=[0-3]?\d)", _plain(line))
        if back and len(line) < 200 and re.search(rf"(?<!cheques )(?<!cheques-)(?:{_SHUT}|en vacances)", near) and (m := _RANGE.match(_plain(line), back.end())) and not m["link"]:
            if (span := _period(m, today)) and today < span[0] <= today + timedelta(days=200):
                known = any(x.last_day >= span[0] - timedelta(days=3) and x.first_day < span[0] for x in out.values())
                if not known:
                    keep([(today, span[0] - timedelta(days=1))], " / ".join(lines[max(0, n - 3):n + 1]), 0)
    return sorted(out.values(), key=lambda x: (x.first_day, x.last_day))


# -------------------------------------------------------------- special days

_SPECIAL = re.compile(r"(?:horaires?|ouvertures?|fermetures?) exceptionnel\w*")
_SPECIAL_DAY = re.compile(rf"([0-3]?\d)[/.]([01]?\d)[/.](20\d\d)\s*:?\s*(ferme(?![a-z])|{_TIME})")


def _special(objects: list[dict], page: str, today: date) -> tuple[list[Notice], dict[date, set]]:
    shut, other = [], {}

    def tell(first: date, last: date, spans: list, quote: str) -> None:
        if last < today or first > last or (last - first).days > 120:
            return
        if not spans:
            shut.append(Notice(first, last, quote[:QUOTE], True))
        else:
            for n in range(min(31, (last - first).days + 1)):
                other.setdefault(first + timedelta(days=n), set()).update(spans)

    for o in objects:
        for spec in [*_list(o.get("specialOpeningHoursSpecification")), *_list(o.get("openingHoursSpecification"))]:
            if not isinstance(spec, dict) or spec.get("dayOfWeek"):
                continue
            first, last = _iso(spec.get("validFrom")), _iso(spec.get("validThrough"))
            if first and last:
                span = _opens(spec)
                tell(first, last, [span] if span else [], "")
    s = _plain(page).replace("\n", " ")
    for title in _SPECIAL.finditer(s):
        block, at = s[title.end():title.end() + 600], 0
        for m in _SPECIAL_DAY.finditer(block):
            if m.start() - at > 60:  # the list is over
                break
            day = _date(int(m[1]), int(m[2]), int(m[3]))
            follow = _SPECIAL_DAY.search(block, m.end())
            tail = block[m.start(4):min(follow.start() if follow else len(block), m.start(4) + 60)]
            at = m.end() if m[4].startswith("ferme") else m.start(4) + max([x.end() for x in _SPAN.finditer(tail)], default=0)
            spans = [] if m[4].startswith("ferme") else _spans(tail)
            if day and (spans or m[4].startswith("ferme")):
                tell(day, day, spans, block[m.start():at])
    return shut, {d: spans for d, spans in other.items() if d >= today}


# ---------------------------------------------------------------------- all

_EXCEPT = re.compile(rf"(?:sauf|excepte)s? (?:les? )?{_DAY}")


def _doubtful(hours: str, words: str) -> bool:
    """ "Ouvert tous les jours, sauf le lundi midi", and hours that say nothing of it. Or a service of 45 minutes."""
    times = [(int(a) * 60 + int(b), int(c) * 60 + int(d)) for a, b, c, d in re.findall(r"(\d\d):(\d\d)-(\d\d):(\d\d)", hours)]
    if any(0 < end - start < 60 for start, end in times):
        return True
    if "off" in hours:
        return False
    words = _plain(words)
    return hours.startswith("Mo-Su") and any(
        not re.search(r"ferm\w+[^.\n]{0,60}$", words[max(0, m.start() - 80):m.start()]) for m in _EXCEPT.finditer(words))


def read(pages: list[str], today: date) -> Reading:
    """`pages`: the first one, then those it links to about hours and news."""
    out = Reading()
    notices: dict[tuple[date, date], Notice] = {}
    other: dict[date, set] = {}
    written, given, said = set(), set(), []
    for page in pages:
        page = page[:MAX_PAGE]
        objects, words = _objects(page), "\n".join(line[:MAX_LINE] for line in text(page)[:MAX_TEXT].split("\n"))
        given.add(_hours_in_data(objects))
        written.add(hours_in_text(words))
        said.append(words)
        shut, more = _special(objects, words, today)
        other |= more
        for x in [*shut, *closures_in_text(words, today)]:
            known = notices.get((x.first_day, x.last_day))
            if not known or x.sure and not known.sure:
                notices[(x.first_day, x.last_day)] = x
    # What people read there wins over what is meant for machines: it is the one kept up to date.
    for hours in (written, given):
        hours.discard("")
        if hours:
            out.hours = hours.pop() if len(hours) == 1 else CONFLICT
            break
    if out.hours == CONFLICT or out.hours and _doubtful(out.hours, "\n".join(said)):
        out.hours = ""
    out.special = "; ".join(f"{d.year} {MONTHS[d.month - 1]} {d.day:02d} {_write(s)}" for d, s in sorted(other.items()))
    # A day given as data settles what a sentence says of it.
    def inside(x: Notice, y: Notice) -> bool:
        return y is not x and y.first_day <= x.first_day and x.last_day <= y.last_day and (y.sure or not x.sure)
    out.notices = sorted((x for x in notices.values() if not any(inside(x, y) for y in notices.values())),
                         key=lambda x: (x.first_day, x.last_day))
    return out


_USEFUL = re.compile(r"horaire|contact|actu|news|infos?(?:rmations?)?[ -]?pratiques|nous trouver|venir|acces")


def links(page: str, url: str) -> list[str]:
    """At most two pages of the same site that may say when it is open."""
    host, found = urlsplit(url).hostname, {}
    for m in re.finditer(r"""(?is)<a\b[^>]{0,500}?href=["']([^"'#]{1,500})[^>]{0,1000}>(.{0,300}?)</a>""", page):
        try:
            to = urljoin(url, html.unescape(m[1])).split("#")[0]
            parts = urlsplit(to)
        except ValueError:
            continue
        about = _plain(f"{parts.path} {text(m[2])}")
        if (parts.scheme in ("http", "https") and parts.hostname == host and to.rstrip("/") != url.rstrip("/")
                and (hit := _USEFUL.search(about)) and not re.search(r"\.(pdf|jpe?g|png|webp|docx?)$", parts.path.lower())):
            found.setdefault(to, ("horaire", "actu", "news", "contact").index(hit[0]) if hit[0] in ("horaire", "actu", "news", "contact") else 4)
    return sorted(found, key=lambda u: (found[u], len(u)))[:2]


if __name__ == "__main__":
    # A page can be made to keep a pattern busy for hours: site_checks.py runs this apart, and stops it.
    asked = json.load(sys.stdin)
    if "url" in asked:
        json.dump(links(asked["page"][:MAX_PAGE], asked["url"]), sys.stdout)
    else:
        got = read(asked["pages"], date.fromisoformat(asked["today"]))
        json.dump({"hours": got.hours, "special": got.special,
                   "notices": [[str(n.first_day), str(n.last_day), n.quote, n.sure] for n in got.notices]}, sys.stdout)
