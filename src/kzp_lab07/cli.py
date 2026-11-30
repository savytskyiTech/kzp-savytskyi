"""Командний рядок лабораторної роботи № 7."""

import argparse
import sys
from pathlib import Path

from .analysis import summarize
from .errors import DataError
from .loader import load_visits
from .reporting import format_report, write_report


def _print_data_error(error: DataError) -> None:
    """Виводить помилку даних українською у stderr."""
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(f"Помилка даних: {error}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """Читає CSV, обчислює підсумок та записує звіт."""
    parser = argparse.ArgumentParser(description="Об’єктний звіт за візитами до ветклініки")
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_report", type=Path)
    args = parser.parse_args(argv)
    try:
        visits = load_visits(args.input_csv)
        write_report(args.output_report, format_report(summarize(visits)))
    except DataError as error:
        _print_data_error(error)
        return 2
    except OSError as error:
        print(f"File error: {error.strerror} ({error.filename})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
