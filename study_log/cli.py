"""Command line interface for study-log-cli."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

from . import __version__
from .stats import PERIODS, summarize
from .storage import Store, StudyLogError

SUBJECT_COLUMN = 24
SUBJECT_CAP = 23  # longer subjects are shortened with a trailing "~"


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser with all sub-commands."""
    parser = argparse.ArgumentParser(
        prog="study-log",
        description="A tiny command-line study check-in tool (records are stored as JSON).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--data",
        metavar="FILE",
        help="path to the JSON data file (default: $STUDY_LOG_FILE or ~/.study-log/records.json)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    add_parser = subparsers.add_parser("add", help="add a study record")
    add_parser.add_argument("subject", help="what you studied, e.g. Python")
    add_parser.add_argument("minutes", type=int, help="duration in minutes (1-1440)")
    add_parser.add_argument(
        "--date", default=None, metavar="YYYY-MM-DD", help="study date (default: today)"
    )
    add_parser.add_argument("--note", default="", help="optional note")

    list_parser = subparsers.add_parser("list", help="list study records")
    list_parser.add_argument(
        "--date", default=None, metavar="YYYY-MM-DD", help="only records on this date"
    )
    list_parser.add_argument(
        "--subject", default=None, help="only records whose subject contains this text"
    )
    list_parser.add_argument(
        "--limit", type=int, default=20, help="maximum number of records to show (default: 20)"
    )

    stats_parser = subparsers.add_parser("stats", help="summarise study time")
    stats_parser.add_argument(
        "--period", choices=PERIODS, default="week", help="time range (default: week)"
    )
    stats_parser.add_argument(
        "--date",
        default=None,
        metavar="YYYY-MM-DD",
        help="reference date for the period (default: today)",
    )

    remove_parser = subparsers.add_parser("remove", help="delete a record by id")
    remove_parser.add_argument("id", help="record id shown by 'list'")

    export_parser = subparsers.add_parser("export", help="export all records")
    export_parser.add_argument("output", help="destination file")
    export_parser.add_argument(
        "--format", choices=("json", "csv"), default="json", help="export format (default: json)"
    )

    return parser


def _cmd_add(store: Store, args: argparse.Namespace) -> int:
    record = store.add(args.subject, args.minutes, on_date=args.date, note=args.note)
    print(f"Added [{record.id}] {record.date} {record.subject} {record.minutes} min")
    return 0


def _cmd_list(store: Store, args: argparse.Namespace) -> int:
    records = store.list(on_date=args.date, subject=args.subject, limit=args.limit)
    if not records:
        print("No records found.")
        return 0
    print(f"{'ID':<10}{'DATE':<12}{'MIN':>5}  {'SUBJECT':<{SUBJECT_COLUMN}}NOTE")
    for record in records:
        subject = record.subject
        if len(subject) > SUBJECT_COLUMN:
            subject = subject[:SUBJECT_CAP] + "~"
        print(f"{record.id:<10}{record.date:<12}{record.minutes:>5}  {subject:<{SUBJECT_COLUMN}}{record.note}")
    print(f"{len(records)} record(s).")
    return 0


def _cmd_stats(store: Store, args: argparse.Namespace) -> int:
    ref = date.fromisoformat(args.date) if args.date else date.today()
    summary = summarize(store.load(), period=args.period, ref=ref)
    span = f"{summary.start} .. {summary.end}" if summary.start else "all time"
    print(f"Period: {summary.period} ({span})")
    print(f"Sessions: {summary.sessions}")
    print(f"Total: {summary.total_minutes} min")
    print(f"Average: {summary.average_minutes} min per session")
    print(f"Current streak: {summary.streak} day(s)")
    if not summary.by_subject:
        print("No records in this period.")
        return 0
    print("By subject:")
    for subject, minutes in summary.by_subject.items():
        share = minutes * 100.0 / summary.total_minutes if summary.total_minutes else 0.0
        print(f"  {subject:<20}{minutes:>5} min  ({share:4.1f}%)")
    return 0


def _cmd_remove(store: Store, args: argparse.Namespace) -> int:
    record = store.remove(args.id)
    print(f"Removed [{record.id}] {record.date} {record.subject} {record.minutes} min")
    return 0


def _cmd_export(store: Store, args: argparse.Namespace) -> int:
    count = store.export(args.output, fmt=args.format)
    print(f"Exported {count} record(s) to {Path(args.output)} ({args.format})")
    return 0


HANDLERS = {
    "add": _cmd_add,
    "list": _cmd_list,
    "stats": _cmd_stats,
    "remove": _cmd_remove,
    "export": _cmd_export,
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    store = Store(args.data)
    try:
        return HANDLERS[args.command](store, args)
    except (StudyLogError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
