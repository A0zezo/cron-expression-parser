"""A five-field cron parser: parse, match, and find the next run time.

Fields are minute, hour, day-of-month, month, day-of-week. Each accepts `*`,
lists (`1,15`), ranges (`9-17`), steps (`*/15`, `0-30/10`) and three-letter names
(`jan`, `mon`). Day-of-week is 0 or 7 for Sunday, and Python's Monday=0 weekday
is converted rather than assumed.

When both day-of-month and day-of-week are restricted, a day matches if either
one matches. That is the POSIX behaviour, and it surprises people, so the demo
shows it.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

FIELD_LIMITS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
FIELD_NAMES = ("minute", "hour", "day-of-month", "month", "day-of-week")

MONTH_NAMES = {name: i + 1 for i, name in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DOW_NAMES = {name: i for i, name in enumerate(["sun", "mon", "tue", "wed", "thu", "fri", "sat"])}


def _to_int(token: str, names: dict, field: str) -> int:
    token = token.strip().lower()
    if token in names:
        return names[token]
    try:
        return int(token)
    except ValueError:
        raise ValueError(f"{field}: {token!r} is not a number or a known name") from None


class CronExpression:
    def __init__(self, expression: str):
        if not isinstance(expression, str):
            raise TypeError("expression must be a string")
        parts = expression.split()
        if len(parts) != 5:
            raise ValueError(f"expected 5 fields, got {len(parts)}: {expression!r}")
        names = ({}, {}, {}, MONTH_NAMES, DOW_NAMES)
        parsed = []
        for part, (lo, hi), field, name_map in zip(parts, FIELD_LIMITS, FIELD_NAMES, names):
            parsed.append(self._parse_field(part, lo, hi, field, name_map))
        self.minutes, self.hours, self.days, self.months, self.weekdays = parsed
        self.weekdays = {0 if w == 7 else w for w in self.weekdays}
        self.expression = expression
        self.dom_restricted = parts[2] != "*"
        self.dow_restricted = parts[4] != "*"

    @staticmethod
    def _parse_field(part: str, lo: int, hi: int, field: str, names: dict) -> set:
        values = set()
        for chunk in part.split(","):
            if not chunk:
                raise ValueError(f"{field}: empty list element in {part!r}")
            step = 1
            if "/" in chunk:
                chunk, step_text = chunk.split("/", 1)
                try:
                    step = int(step_text)
                except ValueError:
                    raise ValueError(f"{field}: bad step {step_text!r}") from None
                if step <= 0:
                    raise ValueError(f"{field}: step must be positive")
            if chunk == "*":
                start, end = lo, hi
            elif "-" in chunk:
                a, b = chunk.split("-", 1)
                start, end = _to_int(a, names, field), _to_int(b, names, field)
            else:
                start = end = _to_int(chunk, names, field)
            if start > end:
                raise ValueError(f"{field}: range {chunk!r} runs backwards")
            if start < lo or end > hi:
                raise ValueError(f"{field}: {chunk!r} outside {lo}-{hi}")
            values.update(range(start, end + 1, step))
        return values

    # ---------- matching ----------
    def _day_matches(self, day: date) -> bool:
        if day.month not in self.months:
            return False
        dom_ok = day.day in self.days
        cron_dow = (day.weekday() + 1) % 7        # Python Monday=0 -> cron Sunday=0
        dow_ok = cron_dow in self.weekdays
        if self.dom_restricted and self.dow_restricted:
            return dom_ok or dow_ok
        return dom_ok and dow_ok

    def matches(self, when: datetime) -> bool:
        return (when.minute in self.minutes
                and when.hour in self.hours
                and self._day_matches(when.date()))

    # ---------- next run ----------
    def next_run(self, after: datetime | None = None, max_years: int = 4):
        """First matching minute strictly after `after`, or None if there is none in range."""
        after = after or datetime.now()
        start = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
        limit = start.date() + timedelta(days=int(365.25 * max_years) + 1)
        hours = sorted(self.hours)
        minutes = sorted(self.minutes)
        day = start.date()
        while day <= limit:
            if self._day_matches(day):
                for h in hours:
                    for m in minutes:
                        candidate = datetime(day.year, day.month, day.day, h, m)
                        if candidate >= start:
                            return candidate
            day += timedelta(days=1)
        return None

    def next_runs(self, count: int = 5, after: datetime | None = None):
        out = []
        cursor = after or datetime.now()
        for _ in range(count):
            nxt = self.next_run(cursor)
            if nxt is None:
                break
            out.append(nxt)
            cursor = nxt
        return out

    def __repr__(self):
        return f"CronExpression({self.expression!r})"
