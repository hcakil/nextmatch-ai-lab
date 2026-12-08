import json
from pathlib import Path

from pydantic import ValidationError

from evals.models import Record


class RecordLoadError(ValueError):
    """Raised when a dataset file cannot be loaded; the message names file, line and field."""


def _describe(error: ValidationError) -> str:
    parts = []
    for item in error.errors():
        field = ".".join(str(part) for part in item["loc"]) or "<record>"
        parts.append(f"field '{field}': {item['msg']}")
    return "; ".join(parts)


def load_records(path: Path) -> list[Record]:
    """Load a JSONL dataset, one record per line, in file order."""
    records: list[Record] = []
    first_seen: dict[str, int] = {}

    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue

            where = f"{path}:{line_number}"
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise RecordLoadError(f"{where}: invalid JSON ({error.msg})") from error

            try:
                record = Record.model_validate(data)
            except ValidationError as error:
                raise RecordLoadError(f"{where}: {_describe(error)}") from error

            if record.id in first_seen:
                raise RecordLoadError(
                    f"{where}: duplicate id '{record.id}' "
                    f"(first seen on line {first_seen[record.id]})"
                )
            first_seen[record.id] = line_number
            records.append(record)

    return records
