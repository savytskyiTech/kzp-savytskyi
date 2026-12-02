"""Читання CSV та перетворення рядків на типізовані записи."""

from pathlib import Path


def load_records(path: Path) -> list[dict[str, object]]:
    """Читає CSV-файл, перетворює поля та перевіряє записи."""
    # TODO (Issue "Завантаження"): csv.DictReader, encoding="utf-8", newline="",
    # перевірка заголовка варіанта, DataError з номером рядка та raise ... from.
    raise NotImplementedError
