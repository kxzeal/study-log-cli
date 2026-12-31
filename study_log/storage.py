"""JSON-backed storage for study records.

The data file is a small JSON document::

    {"version": 1, "records": [{"id": "...", "date": "2026-12-31", ...}]}

Only the Python standard library is used, and writes are atomic so that an
interrupted command never leaves a half-written file behind.
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path

DATA_VERSION = 1
MAX_SUBJECT_LENGTH = 60
MAX_MINUTES = 1440
CSV_FIELDS = ("id", "date", "subject", "minutes", "note", "created_at")


class StudyLogError(Exception):
    """Base class for all expected study-log errors."""


class ValidationError(StudyLogError):
    """Raised when user input is not valid."""


class StorageError(StudyLogError):
    """Raised when the data file cannot be read or written."""


@dataclass(frozen=True)
class Record:
    """A single study session."""

    id: str
    date: str
    subject: str
    minutes: int
    note: str = ""
    created_at: str = ""

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def default_data_path() -> Path:
    """Return the data file path, honouring ``$STUDY_LOG_FILE`` if set."""
    override = os.environ.get("STUDY_LOG_FILE")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".study-log" / "records.json"


def normalize_subject(subject: str) -> str:
    """Validate a subject name and collapse repeated whitespace."""
    if not isinstance(subject, str):
        raise ValidationError("subject must be a string")
    cleaned = " ".join(subject.split())
    if not cleaned:
        raise ValidationError("subject must not be empty")
    if len(cleaned) > MAX_SUBJECT_LENGTH:
        raise ValidationError(
            f"subject must be at most {MAX_SUBJECT_LENGTH} characters"
        )
    return cleaned


def normalize_minutes(minutes: object) -> int:
    """Validate that ``minutes`` is an integer between 1 and 1440."""
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise ValidationError("minutes must be an integer")
    if not 1 <= minutes <= MAX_MINUTES:
        raise ValidationError(f"minutes must be between 1 and {MAX_MINUTES}")
    return minutes


def normalize_date(value: str, *, allow_future: bool = False) -> str:
    """Validate a ``YYYY-MM-DD`` date and optionally reject future dates."""
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"invalid date {value!r}; expected YYYY-MM-DD") from exc
    if not allow_future and parsed > date.today():
        raise ValidationError("date must not be in the future")
    return parsed.isoformat()


def normalize_note(note: str) -> str:
    """Validate and trim an optional note."""
    if not isinstance(note, str):
        raise ValidationError("note must be a string")
    return note.strip()


class Store:
    """Read and write study records stored in a JSON file."""

    def __init__(self, path: str | os.PathLike[str] | None = None) -> None:
        self.path = Path(path) if path is not None else default_data_path()

    def load(self) -> list[Record]:
        """Return every record, or an empty list when the file is missing."""
        if not self.path.exists():
            return []
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"cannot read {self.path}: {exc}") from exc
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"data file {self.path} is not valid JSON: {exc}"
            ) from exc
        if not isinstance(payload, dict) or payload.get("version") != DATA_VERSION:
            raise StorageError(f"unsupported data format in {self.path}")
        items = payload.get("records")
        if not isinstance(items, list):
            raise StorageError(f"data file {self.path} has no record list")
        records: list[Record] = []
        for item in items:
            try:
                records.append(
                    Record(
                        id=str(item["id"]),
                        date=str(item["date"]),
                        subject=str(item["subject"]),
                        minutes=int(item["minutes"]),
                        note=str(item.get("note", "")),
                        created_at=str(item.get("created_at", "")),
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise StorageError(f"corrupt record in {self.path}: {exc}") from exc
        return records

    def save(self, records: list[Record]) -> None:
        """Atomically write all records to the data file."""
        payload = {"version": DATA_VERSION, "records": [r.as_dict() for r in records]}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                prefix="study-log-", suffix=".json", dir=str(self.path.parent)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(payload, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                os.replace(tmp_name, self.path)
            except BaseException:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
        except OSError as exc:
            raise StorageError(f"cannot write {self.path}: {exc}") from exc

    def add(
        self,
        subject: str,
        minutes: int,
        on_date: str | None = None,
        note: str = "",
    ) -> Record:
        """Validate and append a new record, then persist the file."""
        clean_subject = normalize_subject(subject)
        clean_minutes = normalize_minutes(minutes)
        day = date.today().isoformat() if on_date is None else normalize_date(on_date)
        record = Record(
            id=uuid.uuid4().hex[:8],
            date=day,
            subject=clean_subject,
            minutes=clean_minutes,
            note=normalize_note(note),
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        records = self.load()
        records.append(record)
        self.save(records)
        return record

    def list(
        self,
        on_date: str | None = None,
        subject: str | None = None,
        limit: int | None = None,
    ) -> list[Record]:
        """Return records newest first, optionally filtered."""
        records = self.load()
        if on_date is not None:
            day = normalize_date(on_date)
            records = [r for r in records if r.date == day]
        if subject is not None:
            needle = normalize_subject(subject).casefold()
            records = [r for r in records if needle in r.subject.casefold()]
        records.sort(key=lambda r: (r.date, r.created_at, r.id), reverse=True)
        if limit is not None:
            if limit < 0:
                raise ValidationError("limit must not be negative")
            records = records[:limit]
        return records

    def remove(self, record_id: str) -> Record:
        """Delete one record by id and return it."""
        target = record_id.strip()
        if not target:
            raise ValidationError("record id must not be empty")
        records = self.load()
        for index, record in enumerate(records):
            if record.id == target:
                removed = records.pop(index)
                self.save(records)
                return removed
        raise ValidationError(f"no record with id {target!r}")

    def export(self, destination: str | os.PathLike[str], fmt: str = "json") -> int:
        """Export all records as JSON or CSV and return the number written."""
        fmt = fmt.lower()
        if fmt not in {"json", "csv"}:
            raise ValidationError("format must be 'json' or 'csv'")
        records = self.list()
        dest = Path(destination)
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if fmt == "json":
                payload = {
                    "version": DATA_VERSION,
                    "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "records": [r.as_dict() for r in records],
                }
                dest.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            else:
                with dest.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(
                        handle, fieldnames=list(CSV_FIELDS), lineterminator="\n"
                    )
                    writer.writeheader()
                    for record in records:
                        writer.writerow(record.as_dict())
        except OSError as exc:
            raise StorageError(f"cannot write {dest}: {exc}") from exc
        return len(records)
