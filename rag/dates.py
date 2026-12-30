"""Reads the dates in a question.

Two readers share the same expressions ("June 2023", "2023-06", "Q2 2023", "2023"):

- ``parse_period`` gives the one period a summary question is about, or None.
- ``date_windows`` gives every span of time a question allows, including single days and
  open-ended ones ("before June 2023", "since 2022"), for filtering facts by date.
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
SINGLE = re.compile(rf"\b{_POINT}\b", _FLAGS)


def _range(point: str) -> re.Pattern:
    return re.compile(
        rf"\b(?P<between>between\s+)?(?P<first>{point}|{_MONTH}|q[1-4])"
        rf"(?:\s+(?P<join>to|through|until|till|and)\s+|\s*[-\u2013]\s*)(?P<last>{point})\b",
        _FLAGS,
    )


RANGE = _range(_POINT)
# A single day, or an open-ended period, is not a period to summarize.
_DAY = re.compile(rf"\b{_DAY_POINT}\b", _FLAGS)
_OPEN_ENDED = re.compile(
    rf"\b(?:before|after|since|until|till|by|prior\s+to|up\s+to)\s+"
    rf"(?:the\s+)?(?:(?:start|beginning|end)\s+of\s+)?{_POINT}\b|"
    rf"\b{_POINT}\s+(?:onwards?|and\s+(?:later|earlier))\b",
    _FLAGS,
)

# The same expressions for date_windows, where a day counts as a point too.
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


def parse_period(question: str) -> Optional[Period]:
    """The month, quarter, year or range a question names, or None if there is no single one."""
    if _DAY.search(question):
        return None
    if found := RANGE.search(question):
        first, last = _range_points(found, _point)
        if first.start >= last.end:
            return None
        # "June and July 2023" is one period; "June and October 2023" is not.
        rest = question[: found.start()] + " " + question[found.end():]
        if (_is_list(found) and first.end != last.start) or SINGLE.search(rest):
            return None
        return Period(first.start, last.end)
    if _OPEN_ENDED.search(question):
        return None
    points = {_point(match) for match in SINGLE.findall(question)}
    return points.pop() if len(points) == 1 else None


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

    rest = _TRAILING_BOUND.sub(take_trailing, question)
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
