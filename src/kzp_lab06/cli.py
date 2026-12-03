"""Командний рядок: аргументи, коди завершення, межа обробки помилок."""

import argparse
import sys
from pathlib import Path

from .analysis import make_summary
from .errors import DataError
from .loader import load_records
from .reporting import format_report, write_report


def _print_data_error(error: DataError) -> None:
    """Виводить помилку даних у стандартний потік помилок."""
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(f"Помилка даних: {error}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Обробляє аргументи CLI, будує та записує звіт."""
    parser = argparse.ArgumentParser(description="Звіт за CSV-файлом")
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_report", type=Path)
    args = parser.parse_args(argv)
    try:
        records = load_records(args.input_csv)
        summary = make_summary(records)
        write_report(args.output_report, format_report(summary))
    except DataError as error:
        _print_data_error(error)
        return 2
    except OSError as error:
        print(f"File error: {error.strerror} ({error.filename})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
