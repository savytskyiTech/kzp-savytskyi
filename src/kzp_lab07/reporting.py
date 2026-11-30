"""Текстовий звіт і контекстний менеджер його запису."""

from pathlib import Path
from types import TracebackType
from typing import Self, TextIO

from .models import ReportSummary


def format_report(summary: ReportSummary) -> str:
    """Форматує підсумок зі збереженням текстового формату лабораторної № 6."""
    best = summary.most_expensive
    best_line = (
        f"{best.animal} ({best.visit_date.isoformat()}), {best.final_cost():.2f}"
        if best is not None
        else "немає"
    )
    lines = [
        f"Візитів (cost > {summary.threshold:.2f}): {summary.count}",
        f"Середня вартість: {summary.average_cost:.2f}",
        f"Найдорожчий візит: {best_line}",
        "Візити за видами:",
    ]
    lines.extend(f"  {species}: {count}" for species, count in summary.visits_by_species)
    if not summary.visits_by_species:
        lines.append("  немає")
    lines.append("Власники: " + (", ".join(summary.owners) if summary.owners else "немає"))
    return "\n".join(lines) + "\n"


class ReportWriter:
    """Контекстний менеджер запису звіту з гарантованим закриттям файлу."""

    def __init__(self, path: Path) -> None:
        """Зберігає шлях до відкриття файлу в __enter__."""
        self._path = path
        self._file: TextIO | None = None

    @property
    def closed(self) -> bool:
        """Повертає True, якщо файл ще не відкрито або вже закрито."""
        return self._file is None or self._file.closed

    def __enter__(self) -> Self:
        """Створює каталог і відкриває UTF-8 файл із розділювачем LF."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self._path.open("w", encoding="utf-8", newline="\n")
        return self

    def write(self, text: str) -> None:
        """Записує текст у відкритий файл."""
        if self._file is None or self._file.closed:
            raise ValueError("Звіт не відкрито для запису")
        self._file.write(text)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Закриває файл і залишає виняток видимим для виклику."""
        if self._file is not None:
            self._file.close()


def write_report(path: Path, text: str) -> None:
    """Записує звіт через ReportWriter."""
    with ReportWriter(path) as writer:
        writer.write(text)
