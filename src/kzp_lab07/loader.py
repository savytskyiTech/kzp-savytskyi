"""Читання CSV та створення перевірених об’єктів візитів."""

import csv
from datetime import date
from pathlib import Path

from .errors import DataError
from .models import RoutineVisit, UrgentVisit, VetVisit

REQUIRED_FIELDS = frozenset({"animal", "species", "owner", "date", "diagnosis", "cost"})
OPTIONAL_FIELDS = frozenset({"urgency"})
VISIT_KINDS: dict[str, type[VetVisit]] = {"routine": RoutineVisit, "urgent": UrgentVisit}


def parse_date(value: str) -> date:
    """Перетворює дату лише у форматі YYYY-MM-DD."""
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError("неповний або альтернативний формат дати")
    except ValueError as error:
        raise ValueError("Поле date має бути датою YYYY-MM-DD") from error
    return parsed


def build_visit(row: dict[str | None, str | list[str] | None], row_number: int) -> VetVisit:
    """Перетворює один рядок CSV на плановий або ургентний візит."""
    try:
        if None in row:
            raise ValueError("Поле CSV: зайві значення після останнього стовпця")
        for name in sorted(REQUIRED_FIELDS | (OPTIONAL_FIELDS & row.keys())):
            if row.get(name) is None:
                raise ValueError(f"Поле {name}: відсутнє значення")
        visit_date = parse_date(str(row["date"]).strip())
        try:
            cost = float(str(row["cost"]))
        except ValueError as error:
            raise ValueError("Поле cost має бути числом") from error
        urgency = str(row.get("urgency") or "").strip().lower() or "routine"
        visit_class = VISIT_KINDS.get(urgency)
        if visit_class is None:
            raise ValueError("Поле urgency має бути routine або urgent")
        return visit_class(
            animal=str(row["animal"]),
            species=str(row["species"]),
            owner=str(row["owner"]),
            visit_date=visit_date,
            diagnosis=str(row["diagnosis"]),
            cost=cost,
        )
    except ValueError as error:
        raise DataError(f"Рядок {row_number}: {error}") from error


def load_visits(path: Path) -> list[VetVisit]:
    """Читає CSV та повертає об’єкти з номерами фізичних рядків у помилках."""
    visits = []
    with path.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        line = 1
        try:
            names = reader.fieldnames or []
            if (
                len(names) != len(set(names))
                or not REQUIRED_FIELDS <= set(names) <= REQUIRED_FIELDS | OPTIONAL_FIELDS
            ):
                error = ValueError("некоректний набір стовпців CSV")
                raise DataError("Рядок 1, заголовок: некоректний набір стовпців CSV") from error
            while True:
                line = reader.line_num + 1
                row = next(reader, None)
                if row is None:
                    break
                line = reader.line_num
                visits.append(build_visit(row, line))
        except (csv.Error, UnicodeError) as error:
            raise DataError(f"Рядок {line}, поле CSV: некоректний CSV або UTF-8") from error
    return visits
