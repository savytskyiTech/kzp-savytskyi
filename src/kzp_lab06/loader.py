"""Читання CSV та перетворення рядків на типізовані записи."""

import csv
from datetime import date
from math import isfinite
from pathlib import Path

from .errors import DataError

FIELDS = ("animal", "species", "owner", "date", "diagnosis", "cost")


def _parse_field(field: str, value: str | None) -> str | date | float:
    """Перевіряє непорожнє значення та перетворює дату або вартість."""
    if value is None or not value.strip():
        raise ValueError("порожнє значення")
    value = value.strip()
    if field == "date":
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("очікується дата YYYY-MM-DD")
        return parsed
    if field == "cost":
        cost = float(value)
        if not isfinite(cost) or cost < 0:
            raise ValueError("очікується скінченна невід’ємна вартість")
        return cost
    return value


def load_records(path: Path) -> list[dict[str, object]]:
    """Читає CSV-файл, перетворює поля та перевіряє записи."""
    records = []
    with path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        line = 1
        try:
            if (
                reader.fieldnames is None
                or len(reader.fieldnames) != len(FIELDS)
                or set(reader.fieldnames) != set(FIELDS)
            ):
                error = ValueError(f"очікуються стовпці: {', '.join(FIELDS)}")
                raise DataError(f"Рядок 1, заголовок: {error}") from error
            while True:
                line = reader.line_num + 1
                row = next(reader, None)
                if row is None:
                    break
                line = reader.line_num
                if None in row:
                    error = ValueError("зайві значення у рядку")
                    raise DataError(f"Рядок {line}, поле CSV: {error}") from error
                record = {}
                for field in FIELDS:
                    try:
                        record[field] = _parse_field(field, row[field])
                    except ValueError as error:
                        raise DataError(
                            f"Рядок {line}, поле {field}: некоректне або порожнє значення"
                        ) from error
                records.append(record)
        except (csv.Error, UnicodeError) as error:
            raise DataError(f"Рядок {line}, поле CSV: некоректний CSV або UTF-8") from error
    return records
