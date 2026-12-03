"""Базові перевірки каркаса: імпорт пакета, DataError, запис звіту."""

from pathlib import Path

import pytest

from kzp_lab06 import DataError
from kzp_lab06.reporting import write_report


def test_data_error_is_value_error() -> None:
    """Перевіряє, що DataError можна ловити як ValueError."""
    with pytest.raises(ValueError):
        raise DataError("Рядок 2: некоректне поле")


def test_write_report_creates_directory_and_utf8(tmp_path: Path) -> None:
    """Перевіряє запис UTF-8 звіту у ще не існуючий каталог."""
    output = tmp_path / "nested" / "report.txt"
    write_report(output, "Готово\n")
    assert output.read_text(encoding="utf-8") == "Готово\n"
