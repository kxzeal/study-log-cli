"""Tests for study_log.stats."""

from __future__ import annotations

import unittest
from datetime import date

from study_log.stats import current_streak, period_range, summarize
from study_log.storage import Record, ValidationError


def make_record(day: str, subject: str, minutes: int) -> Record:
    return Record(id=f"{day}-{subject}", date=day, subject=subject, minutes=minutes)


class PeriodRangeTests(unittest.TestCase):
    def test_today(self) -> None:
        ref = date(2026, 12, 31)
        self.assertEqual(period_range("today", ref), (ref, ref))

    def test_week_starts_on_monday(self) -> None:
        self.assertEqual(
            period_range("week", date(2027, 1, 1)),
            (date(2026, 12, 28), date(2027, 1, 3)),
        )

    def test_month_range(self) -> None:
        self.assertEqual(
            period_range("month", date(2026, 12, 15)),
            (date(2026, 12, 1), date(2026, 12, 31)),
        )

    def test_month_range_leap_february(self) -> None:
        self.assertEqual(
            period_range("month", date(2028, 2, 10)),
            (date(2028, 2, 1), date(2028, 2, 29)),
        )

    def test_all_has_open_bounds(self) -> None:
        self.assertEqual(period_range("all", date(2026, 12, 31)), (None, None))

    def test_unknown_period(self) -> None:
        with self.assertRaises(ValidationError):
            period_range("year", date(2026, 12, 31))


class SummarizeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.records = [
            make_record("2026-12-28", "Python", 60),
            make_record("2026-12-28", "English", 30),
            make_record("2026-12-29", "Python", 45),
            make_record("2026-12-30", "Math", 90),
            make_record("2027-01-05", "Python", 120),
        ]

    def test_all_sums_and_groups(self) -> None:
        summary = summarize(self.records, "all")
        self.assertEqual(summary.sessions, 5)
        self.assertEqual(summary.total_minutes, 345)
        self.assertEqual(summary.average_minutes, 69)
        self.assertEqual(
            summary.by_subject, {"Python": 225, "Math": 90, "English": 30}
        )
        self.assertIsNone(summary.start)

    def test_today_only(self) -> None:
        summary = summarize(self.records, "today", date(2026, 12, 29))
        self.assertEqual(summary.sessions, 1)
        self.assertEqual(summary.total_minutes, 45)
        self.assertEqual(summary.by_subject, {"Python": 45})

    def test_week_ignores_other_days(self) -> None:
        summary = summarize(self.records, "week", date(2026, 12, 29))
        self.assertEqual((summary.start, summary.end), ("2026-12-28", "2027-01-03"))
        self.assertEqual(summary.sessions, 4)
        self.assertEqual(summary.total_minutes, 225)
        self.assertEqual(
            summary.by_subject, {"Python": 105, "Math": 90, "English": 30}
        )

    def test_month_excludes_january(self) -> None:
        summary = summarize(self.records, "month", date(2026, 12, 31))
        self.assertEqual(summary.sessions, 4)
        self.assertEqual(summary.total_minutes, 225)

    def test_empty_period(self) -> None:
        summary = summarize(self.records, "month", date(2026, 11, 15))
        self.assertEqual(summary.sessions, 0)
        self.assertEqual(summary.total_minutes, 0)
        self.assertEqual(summary.average_minutes, 0)
        self.assertEqual(summary.by_subject, {})

    def test_average_is_rounded(self) -> None:
        records = [
            make_record("2026-12-01", "Python", 35),
            make_record("2026-12-02", "Python", 45),
            make_record("2026-12-03", "Python", 50),
        ]
        self.assertEqual(summarize(records, "all").average_minutes, 43)


class StreakTests(unittest.TestCase):
    def test_counts_consecutive_days_ending_today(self) -> None:
        records = [
            make_record("2026-12-28", "Python", 30),
            make_record("2026-12-29", "Python", 30),
            make_record("2026-12-30", "Python", 30),
        ]
        self.assertEqual(current_streak(records, date(2026, 12, 30)), 3)

    def test_idle_today_keeps_yesterdays_streak(self) -> None:
        records = [
            make_record("2026-12-29", "Python", 30),
            make_record("2026-12-30", "Python", 30),
        ]
        self.assertEqual(current_streak(records, date(2026, 12, 31)), 2)

    def test_gap_breaks_the_streak(self) -> None:
        records = [
            make_record("2026-12-28", "Python", 30),
            make_record("2026-12-30", "Python", 30),
        ]
        self.assertEqual(current_streak(records, date(2026, 12, 30)), 1)

    def test_no_records(self) -> None:
        self.assertEqual(current_streak([], date(2026, 12, 30)), 0)


if __name__ == "__main__":
    unittest.main()
