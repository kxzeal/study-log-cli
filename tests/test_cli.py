"""Tests for study_log.cli."""

from __future__ import annotations

import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path

from study_log import __version__
from study_log.cli import main


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp_path = Path(self._tmp.name)
        self.data = self.tmp_path / "records.json"

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--data", str(self.data), *args])
        return code, out.getvalue(), err.getvalue()

    def test_add_and_list(self) -> None:
        code, out, err = self.run_cli(
            "add", "Python", "45", "--date", "2026-12-30", "--note", "unittest"
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertRegex(out, r"^Added \[[0-9a-f]{8}\] 2026-12-30 Python 45 min\n$")
        code, out, err = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("ID", out)
        self.assertIn("Python", out)
        self.assertIn("unittest", out)
        self.assertIn("1 record(s).", out)

    def test_list_empty(self) -> None:
        code, out, err = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "No records found.")

    def test_add_rejects_bad_minutes(self) -> None:
        code, out, err = self.run_cli("add", "Python", "0")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("between 1 and 1440", err)
        self.assertFalse(self.data.exists())

    def test_add_rejects_future_date(self) -> None:
        code, out, err = self.run_cli("add", "Python", "30", "--date", "2999-01-01")
        self.assertEqual(code, 2)
        self.assertIn("future", err)

    def test_list_filters(self) -> None:
        self.run_cli("add", "Python", "30", "--date", "2026-12-01")
        self.run_cli("add", "Math", "40", "--date", "2026-12-02")
        code, out, _ = self.run_cli("list", "--subject", "python")
        self.assertEqual(code, 0)
        self.assertIn("Python", out)
        self.assertNotIn("Math", out)
        self.assertIn("1 record(s).", out)
        code, out, _ = self.run_cli("list", "--date", "2026-12-02")
        self.assertIn("Math", out)
        self.assertNotIn("Python", out)

    def test_stats_output(self) -> None:
        self.run_cli("add", "Python", "45", "--date", "2026-12-28")
        self.run_cli("add", "Python", "30", "--date", "2026-12-29")
        code, out, err = self.run_cli("stats", "--period", "week", "--date", "2026-12-29")
        self.assertEqual(code, 0)
        self.assertIn("Period: week (2026-12-28 .. 2027-01-03)", out)
        self.assertIn("Sessions: 2", out)
        self.assertIn("Total: 75 min", out)
        self.assertIn("Average: 38 min per session", out)
        self.assertIn("Python", out)
        self.assertIn("100.0%", out)

    def test_stats_without_records(self) -> None:
        code, out, _ = self.run_cli("stats", "--period", "month", "--date", "2026-12-29")
        self.assertEqual(code, 0)
        self.assertIn("No records in this period.", out)

    def test_stats_rejects_bad_date(self) -> None:
        code, out, err = self.run_cli("stats", "--date", "2026-99-99")
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_remove(self) -> None:
        _, out, _ = self.run_cli("add", "Python", "30", "--date", "2026-12-01")
        record_id = out.split("[")[1].split("]")[0]
        code, out, _ = self.run_cli("remove", record_id)
        self.assertEqual(code, 0)
        self.assertIn(f"Removed [{record_id}]", out)
        code, out, err = self.run_cli("remove", record_id)
        self.assertEqual(code, 2)
        self.assertIn("no record with id", err)

    def test_export_csv(self) -> None:
        self.run_cli("add", "Python", "30", "--date", "2026-12-01", "--note", "basics")
        target = self.tmp_path / "out.csv"
        code, out, _ = self.run_cli("export", str(target), "--format", "csv")
        self.assertEqual(code, 0)
        self.assertIn("Exported 1 record(s)", out)
        with target.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["subject"], "Python")
        self.assertEqual(rows[0]["minutes"], "30")

    def test_export_json(self) -> None:
        self.run_cli("add", "Math", "40", "--date", "2026-12-02")
        target = self.tmp_path / "out.json"
        code, out, _ = self.run_cli("export", str(target))
        self.assertEqual(code, 0)
        self.assertIn("(json)", out)
        self.assertIn('"subject": "Math"', target.read_text(encoding="utf-8"))

    def test_corrupt_store_returns_error_code(self) -> None:
        self.data.write_text("{broken", encoding="utf-8")
        code, out, err = self.run_cli("list")
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)

    def test_version(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertEqual(out.getvalue().strip(), f"study-log {__version__}")

    def test_unknown_command_exits_with_usage_error(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            main(["--data", str(self.data), "bogus"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())


if __name__ == "__main__":
    unittest.main()
