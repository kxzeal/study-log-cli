"""Aggregation helpers for study records."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta

from .storage import Record, ValidationError

PERIODS = ("today", "week", "month", "all")


@dataclass
class Summary:
    """Aggregated study time for a period."""

    period: str
    start: str | None
    end: str | None
    sessions: int
    total_minutes: int
    by_subject: dict[str, int] = field(default_factory=dict)
    streak: int = 0

    @property
    def average_minutes(self) -> int:
        """Mean session length, rounded to the nearest minute."""
        if not self.sessions:
            return 0
        return round(self.total_minutes / self.sessions)


def period_range(period: str, ref: date) -> tuple[date | None, date | None]:
    """Return the inclusive ``(start, end)`` dates for a period."""
    if period == "all":
        return None, None
    if period == "today":
        return ref, ref
    if period == "week":
        start = ref - timedelta(days=ref.weekday())
        return start, start + timedelta(days=6)
    if period == "month":
        start = ref.replace(day=1)
        next_month = (start + timedelta(days=32)).replace(day=1)
        return start, next_month - timedelta(days=1)
    raise ValidationError(
        f"unknown period {period!r}; expected one of: {', '.join(PERIODS)}"
    )


def current_streak(records: list[Record], ref: date | None = None) -> int:
    """Count consecutive study days ending at ``ref`` (or yesterday if idle)."""
    days = {record.date for record in records}
    cursor = ref or date.today()
    if cursor.isoformat() not in days:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor.isoformat() in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def summarize(
    records: list[Record], period: str = "all", ref: date | None = None
) -> Summary:
    """Summarise records inside ``period`` relative to ``ref``."""
    ref_day = ref or date.today()
    start, end = period_range(period, ref_day)
    selected: list[Record] = []
    for record in records:
        day = date.fromisoformat(record.date)
        if start is not None and day < start:
            continue
        if end is not None and day > end:
            continue
        selected.append(record)
    totals: Counter[str] = Counter()
    for record in selected:
        totals[record.subject] += record.minutes
    by_subject = dict(sorted(totals.items(), key=lambda kv: (-kv[1], kv[0].casefold())))
    return Summary(
        period=period,
        start=start.isoformat() if start else None,
        end=end.isoformat() if end else None,
        sessions=len(selected),
        total_minutes=sum(record.minutes for record in selected),
        by_subject=by_subject,
        streak=current_streak(records, ref_day),
    )
