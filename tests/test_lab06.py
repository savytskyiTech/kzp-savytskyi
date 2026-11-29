"""Перевірки CSV, відбору, детермінованого звіту та командного рядка."""

import csv
from datetime import date
from pathlib import Path

import pytest

from kzp_lab06 import DataError
from kzp_lab06.analysis import THRESHOLD, make_summary
from kzp_lab06.cli import main
from kzp_lab06.loader import FIELDS, load_records
from kzp_lab06.reporting import format_report

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "input.csv"
EXPECTED_REPORT = (
    "Візитів (cost > 500.00): 4\n"
    "Середня вартість: 925.00\n"
    "Найдорожчий візит: Рекс (2026-03-14), 1800.00\n"
    "Візити за видами:\n"
    "  cat: 1\n"
    "  dog: 2\n"
    "  parrot: 1\n"
    "Власники: Бондар, Іван, Коваль, Мельник\n"
)
EMPTY_REPORT = (
    "Візитів (cost > 500.00): 0\n"
    "Середня вартість: 0.00\n"
    "Найдорожчий візит: немає\n"
    "Візити за видами:\n"
    "  немає\n"
    "Власники: немає\n"
)


def write_csv(tmp_path: Path, rows: list[dict[str, object]]) -> Path:
    """Записує тимчасовий CSV зі стандартним заголовком."""
    path = tmp_path / "input.csv"
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def visit(**changes: object) -> dict[str, object]:
    """Створює рядок візиту з потрібними змінами для перевірки."""
    return {
        "animal": "Рекс",
        "species": "dog",
        "owner": "Коваль",
        "date": "2026-03-14",
        "diagnosis": "Огляд",
        "cost": "700.0",
        **changes,
    }


def test_load_records_types_spaces_and_quoted_commas(tmp_path: Path) -> None:
    """Перевіряє типи, обрізання пробілів і коми всередині полів."""
    path = write_csv(
        tmp_path,
        [
            visit(
                animal=" Рекс ",
                species=" dog ",
                owner=" Бондар, Іван ",
                diagnosis="отит, хронічний",
            )
        ],
    )
    assert load_records(path) == [
        {
            "animal": "Рекс",
            "species": "dog",
            "owner": "Бондар, Іван",
            "date": date(2026, 3, 14),
            "diagnosis": "отит, хронічний",
            "cost": 700.0,
        }
    ]


def test_header_order_is_irrelevant(tmp_path: Path) -> None:
    """Дозволяє довільний порядок обов’язкових стовпців."""
    path = tmp_path / "reordered.csv"
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(reversed(FIELDS)))
        writer.writeheader()
        writer.writerow(visit())
    assert load_records(path)[0]["animal"] == "Рекс"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cost", "abc"),
        ("cost", "-0.01"),
        ("cost", "nan"),
        ("cost", "inf"),
        ("cost", "-inf"),
        ("cost", "1e999"),
        ("cost", "500,50"),
        ("date", "2026-02-30"),
        ("date", "14.03.2026"),
        ("date", "20260314"),
        ("date", "2026-W11-6"),
        *((field, "   ") for field in FIELDS),
    ],
)
def test_invalid_field_has_line_name_and_cause(tmp_path: Path, field: str, value: str) -> None:
    """Помилка містить фізичний рядок, назву поля та першопричину."""
    path = write_csv(tmp_path, [visit(), visit(**{field: value})])
    with pytest.raises(DataError, match=rf"Рядок 3, поле {field}:") as caught:
        load_records(path)
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "header",
    [
        "",
        "animal,species,owner,date,diagnosis\n",
        "animal,species,owner,date,diagnosis,cost,extra\n",
        "animal,species,owner,date,diagnosis,cost,cost\n",
        "animal,species,owner,date,diagnosis,price\n",
    ],
)
def test_invalid_header(tmp_path: Path, header: str) -> None:
    """Відхиляє порожній файл, зайві, відсутні та дубльовані стовпці."""
    path = tmp_path / "invalid.csv"
    path.write_text(header, encoding="utf-8")
    with pytest.raises(DataError, match="Рядок 1, заголовок") as caught:
        load_records(path)
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize(
    ("row", "field"),
    [
        ("Рекс,dog,Коваль,2026-03-14,Огляд\n", "cost"),
        ("Рекс,dog,Коваль,2026-03-14,Огляд,700,зайве\n", "CSV"),
        ('Рекс,dog,"незакриті лапки', "CSV"),
    ],
)
def test_invalid_csv_row(tmp_path: Path, row: str, field: str) -> None:
    """Перевіряє неповний рядок, зайве значення та пошкоджені лапки."""
    path = tmp_path / "invalid.csv"
    path.write_text(
        ",".join(FIELDS) + "\n" + row,
        encoding="utf-8",
    )
    with pytest.raises(DataError, match=rf"Рядок 2, поле {field}") as caught:
        load_records(path)
    assert caught.value.__cause__ is not None


def test_multiline_field_keeps_physical_line_numbers(tmp_path: Path) -> None:
    """Після поля з переносом рядка помилка вказує початок наступного запису."""
    path = write_csv(tmp_path, [visit(diagnosis="отит\nхронічний"), visit(cost="хибне")])
    with pytest.raises(DataError, match="Рядок 4, поле cost"):
        load_records(path)


def test_blank_lines_keep_physical_line_numbers(tmp_path: Path) -> None:
    """Пропущені порожні рядки враховуються в номері помилки."""
    path = tmp_path / "blank_lines.csv"
    path.write_text(
        ",".join(FIELDS) + "\n\n\nРекс,dog,Коваль,2026-03-14,Огляд,хибне\n",
        encoding="utf-8",
    )
    with pytest.raises(DataError, match="Рядок 4, поле cost"):
        load_records(path)


def test_error_inside_multiline_record(tmp_path: Path) -> None:
    """Для багаторядкового запису помилка позначає останній фізичний рядок."""
    path = write_csv(tmp_path, [visit(diagnosis="отит\nхронічний", cost="хибне")])
    with pytest.raises(DataError, match="Рядок 3, поле cost"):
        load_records(path)


def test_invalid_utf8(tmp_path: Path) -> None:
    """Некоректне кодування перетворюється на DataError з першопричиною."""
    path = tmp_path / "invalid.csv"
    path.write_bytes(b"\xff")
    with pytest.raises(DataError) as caught:
        load_records(path)
    assert isinstance(caught.value.__cause__, UnicodeError)


def test_sample_summary_and_exact_report() -> None:
    """Перевіряє всі агрегати, унікальність власників і остаточний текст."""
    records = load_records(SAMPLE)
    summary = make_summary(records)
    assert len(records) >= 6
    assert summary["count"] == 4
    assert summary["by_species"] == {"cat": 1, "dog": 2, "parrot": 1}
    assert summary["owners"] == {"Бондар, Іван", "Коваль", "Мельник"}
    assert summary["average_cost"] == 925.0
    assert summary["most_expensive"]["animal"] == "Рекс"
    assert format_report(summary) == EXPECTED_REPORT
    assert format_report(make_summary(list(reversed(records)))) == EXPECTED_REPORT


@pytest.mark.parametrize("rows", [[], [visit(cost="0"), visit(cost="500.0")]])
def test_empty_selection_and_header_only(tmp_path: Path, rows: list[dict[str, object]]) -> None:
    """Порожній CSV із заголовком та відсіяні записи дають нульовий звіт."""
    summary = make_summary(load_records(write_csv(tmp_path, rows)), "cost")
    assert summary["count"] == 0
    assert summary["by_species"] == {}
    assert summary["owners"] == set()
    assert summary["average_cost"] == 0.0
    assert summary["most_expensive"] is None
    assert summary["metrics"] == {"cost": 0.0}
    assert format_report(summary) == EMPTY_REPORT + "cost: 0.00\n"


def test_strict_threshold_and_custom_default_parameter(tmp_path: Path) -> None:
    """Запис на порозі відсіюється; параметр функції змінює поріг."""
    records = load_records(write_csv(tmp_path, [visit(cost="500.0"), visit(cost="500.01")]))
    assert THRESHOLD == 500.0
    assert make_summary(records)["count"] == 1
    assert make_summary(records, threshold=499.0)["count"] == 2
    assert make_summary(records, threshold=500.01)["count"] == 0


def test_most_expensive_ties_by_date_animal_owner(tmp_path: Path) -> None:
    """За рівної вартості порівнює дату, кличку, а потім власника."""
    rows = [
        visit(animal="Альфа", owner="Андрій", date="2026-03-15"),
        visit(animal="Рекс", owner="Андрій"),
        visit(animal="Альфа", owner="Ярина"),
        visit(animal="Альфа", owner="Богдан"),
    ]
    records = load_records(write_csv(tmp_path, rows))
    for ordered in (records, list(reversed(records))):
        best = make_summary(ordered)["most_expensive"]
        assert (best["date"], best["animal"], best["owner"]) == (
            date(2026, 3, 14),
            "Альфа",
            "Богдан",
        )


def test_metrics_labels_and_unknown_metric() -> None:
    """Додаткова сума враховує лише відібрані записи та заданий підпис."""
    records = load_records(SAMPLE)
    summary = make_summary(records, "cost", "cost", cost="Загальна вартість")
    assert summary["metrics"] == {"cost": 3700.0}
    assert format_report(summary) == EXPECTED_REPORT + "Загальна вартість: 3700.00\n"
    with pytest.raises(ValueError, match="cost"):
        make_summary(records, "owner")


def test_cli_success(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI створює каталог, записує UTF-8 зі LF і повертає нуль."""
    output = tmp_path / "nested" / "summary.txt"
    assert main([str(SAMPLE), str(output)]) == 0
    assert output.read_bytes() == EXPECTED_REPORT.encode("utf-8")
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""


def test_cli_data_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI повідомляє про помилку даних українською та зберігає попередній звіт."""
    path = write_csv(tmp_path, [visit(cost="хибне")])
    output = tmp_path / "summary.txt"
    output.write_text("Попередній звіт\n", encoding="utf-8")
    assert main([str(path), str(output)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Помилка даних: Рядок 2, поле cost:" in captured.err
    assert "Traceback" not in captured.err
    assert output.read_text(encoding="utf-8") == "Попередній звіт\n"


@pytest.mark.parametrize("missing_input", [True, False])
def test_cli_file_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], missing_input: bool
) -> None:
    """Відсутній вхід і неможливість запису дають англійську помилку та код 2."""
    blocked = tmp_path / "blocked"
    blocked.write_text("файл замість каталогу", encoding="utf-8")
    source = tmp_path / "missing.csv" if missing_input else SAMPLE
    assert main([str(source), str(blocked / "summary.txt")]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("File error: ")
    assert "Traceback" not in captured.err
