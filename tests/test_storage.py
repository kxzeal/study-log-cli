"""Tests for study_log.storage."""

from __future__ import annotations

import csv
import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from study_log.storage import (
    CSV_FIELDS,
    Record,
    StorageError,
    Store,
    ValidationError,
    default_data_path,
    normalize_date,
    normalize_minutes,
    normalize_subject,
)


class NormalizeTests(unittest.TestCase):
    def test_subject_is_trimmed_and_spaces_collapsed(self) -> None:
        self.assertEqual(normalize_subject("  Python   basics "), "Python basics")

    def test_empty_subject_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            normalize_subject("   ")

    def test_long_subject_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            normalize_subject("x" * 61)

    def test_minutes_bounds(self) -> None:
        self.assertEqual(normalize_minutes(1), 1)
        self.assertEqual(normalize_minutes(1440), 1440)
        for bad in (0, -5, 1441):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                normalize_minutes(bad)

    def test_minutes_must_be_integer(self) -> None:
        for bad in (True, 30.5, "30"):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                normalize_minutes(bad)

    def test_future_date_is_rejected(self) -> None:
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        with self.assertRaises(ValidationError):
            normalize_date(tomorrow)
        self.assertEqual(normalize_date(date.today().isoformat()), date.today().isoformat())

    def test_invalid_date_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            normalize_date("2026-13-40")


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "data" / "records.json"
        self.store = Store(self.path)

    def test_missing_file_returns_empty_list(self) -> None:
        self.assertEqual(self.store.load(), [])

    def test_add_persists_record(self) -> None:
        record = self.store.add("Python", 45, on_date="2026-12-01", note="  unittest  ")
        self.assertEqual(len(record.id), 8)
        self.assertEqual(record.date, "2026-12-01")
        self.assertEqual(record.subject, "Python")
        self.assertEqual(record.minutes, 45)
        self.assertEqual(record.note, "unittest")
        self.assertTrue(record.created_at.endswith("+00:00"))
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["records"][0]["id"], record.id)
        self.assertEqual(self.store.list(), [record])

    def test_add_defaults_to_today(self) -> None:
        record = self.store.add("Math", 30)
        self.assertEqual(record.date, date.today().isoformat())

    def test_invalid_add_does_not_touch_file(self) -> None:
        with self.assertRaises(ValidationError):
            self.store.add("", 30)
        self.assertFalse(self.path.exists())

    def test_list_filters_and_orders(self) -> None:
        first = self.store.add("Python", 30, on_date="2026-12-01")
        second = self.store.add("Math", 40, on_date="2026-12-02")
        third = self.store.add("Python advanced", 50, on_date="2026-12-02")

        def newest(records: list[Record]) -> list[Record]:
            return sorted(
                records, key=lambda r: (r.date, r.created_at, r.id), reverse=True
            )

        self.assertEqual(self.store.list(), newest([first, second, third]))
        self.assertEqual(self.store.list(on_date="2026-12-02"), newest([second, third]))
        self.assertEqual(self.store.list(subject="python"), newest([first, third]))
        self.assertEqual(len(self.store.list(limit=1)), 1)
        with self.assertRaises(ValidationError):
            self.store.list(limit=-1)

    def test_remove_unknown_id_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.store.remove("deadbeef")

    def test_remove_deletes_record(self) -> None:
        first = self.store.add("Python", 30, on_date="2026-12-01")
        second = self.store.add("Math", 40, on_date="2026-12-02")
        removed = self.store.remove(first.id)
        self.assertEqual(removed, first)
        self.assertEqual(self.store.list(), [second])
        with self.assertRaises(ValidationError):
            self.store.remove(first.id)

    def test_corrupt_json_raises_storage_error(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()

    def test_unsupported_version_raises_storage_error(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text('{"version": 99, "records": []}', encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()

    def test_bad_record_raises_storage_error(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text('{"version": 1, "records": [{"date": "2026-12-01"}]}', encoding="utf-8")
        with self.assertRaises(StorageError):
            self.store.load()

    def test_export_json(self) -> None:
        self.store.add("Python", 30, on_date="2026-12-01")
        self.store.add("Math", 40, on_date="2026-12-02")
        out = Path(self._tmp.name) / "out" / "records.json"
        self.assertEqual(self.store.export(out, "json"), 2)
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 1)
        self.assertEqual(len(payload["records"]), 2)
        self.assertIn("exported_at", payload)

    def test_export_csv(self) -> None:
        self.store.add("Python", 30, on_date="2026-12-01", note="basics")
        self.store.add("Math", 40, on_date="2026-12-02")
        out = Path(self._tmp.name) / "out.csv"
        self.assertEqual(self.store.export(out, "csv"), 2)
        with out.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(tuple(rows[0]), CSV_FIELDS)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1][1:4], ["2026-12-02", "Math", "40"])

    def test_export_rejects_unknown_format(self) -> None:
        with self.assertRaises(ValidationError):
            self.store.export(Path(self._tmp.name) / "x.txt", "xml")

    def test_default_data_path_honours_env(self) -> None:
        with mock.patch.dict(os.environ, {"STUDY_LOG_FILE": "custom.json"}):
            self.assertEqual(default_data_path(), Path("custom.json"))
        with mock.patch.dict(os.environ, {"STUDY_LOG_FILE": ""}):
            self.assertEqual(
                default_data_path(), Path.home() / ".study-log" / "records.json"
            )


if __name__ == "__main__":
    unittest.main()
