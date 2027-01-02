"""Reads the dates in a question.

``date_windows`` gives every span of time a question allows: months, quarters, years, days,
ranges ("10 to 14 June 2023"), lists ("10, 12 and 14 June 2023") and open-ended spans ("before June 2023", "since 2022").
The keyword search filters by them, and summaries are written from the facts inside them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

MONTHS = (
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
)

_YEAR = r"(?:19|20)\d{2}"
_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    r"sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_POINT = (
    rf"(?:{_MONTH}\.?,?\s+(?:of\s+)?{_YEAR}|{_YEAR}-(?:0[1-9]|1[0-2])|"
    rf"q[1-4],?\s+(?:of\s+)?{_YEAR}|{_YEAR}\s+q[1-4]|{_YEAR})"
)
_DAY_POINT = (
    rf"(?:{_YEAR}-\d{{2}}-\d{{2}}|{_MONTH}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+{_YEAR}|"
    rf"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}\.?,?\s+{_YEAR})"
)
_FLAGS = re.IGNORECASE
def _range(point: str) -> re.Pattern:
    return re.compile(
        rf"\b(?P<between>between\s+)?(?P<first>{point}|{_MONTH}|q[1-4])"
        rf"(?:\s+(?P<join>to|through|until|till|and)\s+|\s*[-\u2013]\s*)(?P<last>{point})\b",
        _FLAGS,
    )


_DAY = re.compile(rf"\b{_DAY_POINT}\b", _FLAGS)

# A day range that gives the month or year once: "10 to 14 June 2023", "June 10-14, 2023",
# "28 May to 3 June 2023".
_DAY_NUMBER = r"\d{1,2}(?:st|nd|rd|th)?"
_JOIN = r"(?:\s+(?P<join>to|through|until|till|and)\s+|\s*[-\u2013]\s*)"
_SHORT_DAY_RANGE = re.compile(
    rf"(?<![\w.-])(?P<between>between\s+)?"
    rf"(?P<first>{_DAY_NUMBER}\s+(?:of\s+)?{_MONTH}\.?|{_MONTH}\.?\s+{_DAY_NUMBER}|{_DAY_NUMBER})"
    rf"{_JOIN}(?P<last>{_DAY_POINT})\b",
    _FLAGS,
)
_MONTH_FIRST_DAY_RANGE = re.compile(
    rf"\b(?P<between>between\s+)?(?P<first>(?P<month>{_MONTH})\.?\s+{_DAY_NUMBER})"
    rf"{_JOIN}(?P<last>{_DAY_NUMBER}),?\s+(?P<year>{_YEAR})\b",
    _FLAGS,
)

# A list that gives the month or year once: "10, 12 and 14 June 2023", "June 10, 12 and 14, 2023",
# "June, July and October 2023". An item can be a short range: "1-3, 10 and 14 June 2023".
_TO = r"(?:\s+(?:to|through)\s+|\s*[-\u2013]\s*)"
_COMMA = r"\s*,\s*"
_AND = r"(?:\s*,)?\s+(?:and|or)\s+"
_LIST_DAYS = rf"{_DAY_NUMBER}(?!\d)(?:{_TO}{_DAY_NUMBER}(?!\d))?"
_DAY_ITEM = rf"(?:{_MONTH}\.?\s+{_LIST_DAYS}|{_LIST_DAYS}(?:\s+(?:of\s+)?{_MONTH}\b\.?)?)"
_MONTH_NAME = rf"(?:{_MONTH}\b\.?|q[1-4]\b)"
_MONTH_ITEM = rf"{_MONTH_NAME}(?:{_TO}{_MONTH_NAME})?"


def _list(item: str) -> re.Pattern:
    return re.compile(
        rf"(?<![\w.-])(?P<between>between\s+)?"
        rf"(?P<items>{item}(?:{_COMMA}{item})*{_AND}{item}),?\s+(?:of\s+)?(?P<year>{_YEAR})\b(?!-\d)",
        _FLAGS,
    )


_DAY_LIST = _list(_DAY_ITEM)
_MONTH_LIST = _list(_MONTH_ITEM)
_LIST_SEPARATOR = re.compile(rf"{_AND}|{_COMMA}", _FLAGS)

# Every expression above; a day counts as a point too.
_ANY = rf"(?:{_DAY_POINT}|{_POINT})"
_ANY_RANGE = _range(_ANY)
_ANY_SINGLE = re.compile(rf"\b{_ANY}\b", _FLAGS)
_BOUND = re.compile(
    rf"\b(?P<word>before|after|since|until|till|by|prior\s+to|up\s+to)\s+"
    rf"(?:the\s+)?(?:(?P<edge>start|beginning|end)\s+of\s+)?(?P<point>{_ANY})\b",
    _FLAGS,
)
_TRAILING_BOUND = re.compile(
    rf"\b(?:from\s+)?(?P<point>{_ANY})\s+(?:(?P<later>onwards?|and\s+later)|and\s+earlier)\b", _FLAGS
)


@dataclass(frozen=True)
class Period:
    """Whole months, from the first day of `start` up to but not including `end`."""

    start: date
    end: date

    @property
    def label(self) -> str:
        last = _shift(self.end, -1)
        if self.start == last:
            return month_label(self.start)
        if self.start.month == 1 and last.month == 12:
            years = (self.start.year, last.year)
            return str(years[0]) if years[0] == years[1] else f"{years[0]} to {years[1]}"
        return f"{month_label(self.start)} to {month_label(last)}"


@dataclass(frozen=True)
class Window:
    """From `start` up to but not including `end`; None means open on that side."""

    start: Optional[date] = None
    end: Optional[date] = None


def windows_label(windows: list[Window]) -> str:
    """The windows in words: "June 2023", "10 June 2023 to 14 June 2023", "the time since 2022"."""
    return " and ".join(_window_label(w) for w in windows)


def _window_label(window: Window) -> str:
    start, end = window.start, window.end
    if start and end:
        if start.day == 1 and end.day == 1:
            return Period(start, end).label
        last = end - timedelta(days=1)
        return day_label(start) if start == last else f"{day_label(start)} to {day_label(last)}"
    if start:
        return f"the time since {_moment_label(start)}"
    return f"the time before {_moment_label(end)}" if end else "all time"


def _moment_label(day: date) -> str:
    if day.day > 1:
        return day_label(day)
    return month_label(day) if day.month > 1 else str(day.year)


def day_label(day: date) -> str:
    return f"{day.day} {month_label(day)}"


def month_label(day: date) -> str:
    return f"{MONTHS[day.month - 1]} {day.year}"


def _shift(first_of_month: date, months: int) -> date:
    index = first_of_month.year * 12 + first_of_month.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


def _month_number(name: str) -> int:
    return [m[:3].lower() for m in MONTHS].index(name[:3].lower()) + 1


def _point(text: str, year: Optional[int] = None) -> Period:
    """The period one expression names; `year` is used when the text has none."""
    text = text.lower()
    found = re.search(_YEAR, text)
    year = int(found[0]) if found else year
    assert year is not None  # callers pass a year for a bare month or quarter
    if quarter := re.search(r"q([1-4])", text):
        start = date(year, 3 * int(quarter[1]) - 2, 1)
        return Period(start, _shift(start, 3))
    if iso := re.search(r"\d{4}-(\d{2})", text):
        month = int(iso[1])
    elif name := re.match(_MONTH, text):
        month = _month_number(name[0])
    else:
        return Period(date(year, 1, 1), date(year + 1, 1, 1))
    start = date(year, month, 1)
    return Period(start, _shift(start, 1))


def _range_points(found: re.Match, point) -> tuple:
    """Both ends of a range; the first takes its year from the last when it has none."""
    last = point(found["last"])
    if re.search(_YEAR, found["first"]):
        return point(found["first"]), last
    first = _point(found["first"], year=last.start.year)
    if first.start > last.start:
        first = Period(_shift(first.start, -12), _shift(first.end, -12))  # "November to February 2023"
    return first, last


def _is_list(found: re.Match) -> bool:
    """True for "June and July 2023", False for a range such as "between June and July 2023"."""
    return (found["join"] or "").lower() == "and" and not found["between"]


def _window(text: str) -> Window:
    """The span one expression names. A day that does not exist becomes its whole month."""
    if not _DAY.fullmatch(text):
        period = _point(text)
        return Window(period.start, period.end)
    if iso := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text):
        year, month, day = map(int, iso.groups())
    else:
        year = int(re.search(rf"{_YEAR}$", text)[0])
        month = _month_number(re.search(_MONTH, text, _FLAGS)[0])
        day = int(re.search(r"\d{1,2}", text)[0])
    try:
        start = date(year, month, day)
    except ValueError:
        if not 1 <= month <= 12:
            return Window(date(year, 1, 1), date(year + 1, 1, 1))
        return Window(date(year, month, 1), _shift(date(year, month, 1), 1))
    return Window(start, start + timedelta(days=1))


def _years(months: list[int], year: int) -> list[int]:
    """A year for each month of a list whose last one is in `year`: "November and February 2023"."""
    years = [year]
    for month, following in zip(months[-2::-1], months[:0:-1]):
        years.insert(0, years[0] - (month > following))
    return years


def _spell_out_lists(question: str) -> str:
    """Lists with every item in full: "10, 12 and 14 June 2023" -> "2023-06-10, 2023-06-12, 2023-06-14"."""

    def days(found: re.Match) -> str:
        items = _LIST_SEPARATOR.split(found["items"])
        named = [re.search(_MONTH, item, _FLAGS) for item in items]
        months = [_month_number(name[0]) if name else None for name in named]
        if found["between"] or not any(months):
            return found[0]
        # "June 28, 30 and July 2": a month written first also covers the days after it.
        # "28, 30 June and 2 July": otherwise a day belongs to the next month named.
        for i, name in enumerate(named):
            if name is None and i and named[i - 1] and named[i - 1].start() == 0:
                named[i], months[i] = named[i - 1], months[i - 1]
        for i in range(len(items) - 2, -1, -1):
            months[i] = months[i] or months[i + 1]
        if not all(months):
            return found[0]
        spelled = []
        for item, month, year in zip(items, months, _years(months, int(found["year"]))):
            try:
                ends = [date(year, month, int(n)).isoformat() for n in re.findall(r"\d{1,2}", item)]
            except ValueError:
                ends = [f"{year}-{month:02d}"]  # not a real day: read as its whole month
            spelled.append(" to ".join(ends))
        return ", ".join(spelled)

    def months(found: re.Match) -> str:
        if found["between"]:
            return found[0]
        items = [re.findall(rf"{_MONTH}|q[1-4]", i, _FLAGS) for i in _LIST_SEPARATOR.split(found["items"])]
        names = [name for item in items for name in item]
        numbers = [3 * int(n[1]) - 2 if n[0] in "qQ" else _month_number(n) for n in names]
        years = iter(_years(numbers, int(found["year"])))
        return ", ".join(" to ".join(f"{name} {next(years)}" for name in item) for item in items)

    return _MONTH_LIST.sub(months, _DAY_LIST.sub(days, question))


def _spell_out_days(question: str) -> str:
    """Day ranges with both ends as full dates: "10 to 14 June 2023" -> "2023-06-10 to 2023-06-14"."""

    def spell_out(found: re.Match) -> str:
        groups = found.groupdict()
        text = found["last"]
        if groups.get("month"):
            text = f"{found['month']} {text} {found['year']}"
        last = _window(text)
        if last.end - last.start != timedelta(days=1):
            return found[0]  # not a real day: read as its whole month
        month = re.search(_MONTH, found["first"], _FLAGS)
        number = int(re.search(r"\d{1,2}", found["first"])[0])
        try:
            first = last.start.replace(
                month=_month_number(month[0]) if month else last.start.month, day=number
            )
            if month and first > last.start:
                first = first.replace(year=first.year - 1)  # "28 December to 3 January 2023"
        except ValueError:
            return found[0]
        join = (found["join"] or "to").lower()
        return f"{found['between'] or ''}{first.isoformat()} {join} {last.start.isoformat()}"

    return _SHORT_DAY_RANGE.sub(spell_out, _MONTH_FIRST_DAY_RANGE.sub(spell_out, question))


def _bound(found: re.Match) -> Window:
    point = _window(found["point"])
    word = found["word"].lower()
    edge = (found["edge"] or "").lower()
    if edge:  # "before the end of 2023": the edge is a moment, not a span
        moment = point.end if edge == "end" else point.start
        return Window(start=moment) if word in ("after", "since") else Window(end=moment)
    if word == "after":
        return Window(start=point.end)
    if word == "since":
        return Window(start=point.start)
    if word == "before" or word.startswith("prior"):
        return Window(end=point.start)
    return Window(end=point.end)  # until, till, by, up to: the named period is included


def _merge(windows: list[Window]) -> list[Window]:
    """Windows in date order, with overlapping and adjacent ones joined."""
    merged: list[Window] = []
    for window in sorted(windows, key=lambda w: w.start or date.min):
        last = merged[-1] if merged else None
        if last and (last.end is None or (window.start or date.min) <= last.end):
            end = None if last.end is None or window.end is None else max(last.end, window.end)
            merged[-1] = Window(last.start, end)
        else:
            merged.append(window)
    return merged


def _read(question: str) -> tuple[list[Window], str]:
    """The windows in the question, and the question without the words that name them."""
    closed: list[Window] = []
    bounds: list[Window] = []

    def take_range(found: re.Match) -> str:
        first, last = _range_points(found, _window)
        if _is_list(found) or first.start >= last.end:
            closed.extend(Window(p.start, p.end) for p in (first, last))
        else:
            closed.append(Window(first.start, last.end))
        return " "

    def take_bound(found: re.Match) -> str:
        bounds.append(_bound(found))
        return " "

    def take_trailing(found: re.Match) -> str:
        point = _window(found["point"])
        bounds.append(Window(start=point.start) if found["later"] else Window(end=point.end))
        return " "

    def take_single(found: re.Match) -> str:
        closed.append(_window(found[0]))
        return " "

    rest = _TRAILING_BOUND.sub(take_trailing, _spell_out_days(_spell_out_lists(question)))
    # Ranges first, so "since 2022 until 2024" is one range and not two bounds.
    rest = _ANY_RANGE.sub(take_range, rest)
    rest = _BOUND.sub(take_bound, rest)
    rest = _ANY_SINGLE.sub(take_single, rest)

    # "after 2021 and before 2024" is the time between; "before 2022 or after 2024" is both sides.
    if len(bounds) == 2:
        start = next((b.start for b in bounds if b.start), None)
        end = next((b.end for b in bounds if b.end), None)
        if start and end and start < end:
            bounds = [Window(start, end)]
    return _merge(closed + bounds), rest


def date_windows(question: str) -> list[Window]:
    """Every span of time the question names, in date order; empty when it names none."""
    return _read(question)[0]


def without_dates(question: str) -> str:
    """The question without its dates, so "14 June 2023" is not searched for as words."""
    return _read(question)[1]
