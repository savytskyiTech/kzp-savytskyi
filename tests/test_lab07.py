"""Поведінка моделей, CSV, поліморфного аналізу та CLI лабораторної № 7."""

import csv
import subprocess
import sys
from dataclasses import FrozenInstanceError, dataclass
from datetime import date, datetime
from importlib.metadata import entry_points
from pathlib import Path

import pytest

from kzp_lab06.analysis import make_summary
from kzp_lab06.loader import load_records
from kzp_lab06.reporting import format_report as format_lab06
from kzp_lab07 import DataError, ReportSummary, RoutineVisit, UrgentVisit, VetVisit
from kzp_lab07.analysis import best_visit, expensive_first_key, select_expensive, summarize
from kzp_lab07.cli import main
from kzp_lab07.loader import build_visit, load_visits
from kzp_lab07.reporting import ReportWriter, format_report, write_report

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "input_lab07.csv"
FIELDS = ("animal", "species", "owner", "date", "diagnosis", "cost", "urgency")
EXPECTED = (
    "Візитів (cost > 500.00): 4\n"
    "Середня вартість: 900.00\n"
    "Найдорожчий візит: Рекс (2026-03-14), 1800.00\n"
    "Візити за видами:\n"
    "  cat: 1\n"
    "  dog: 2\n"
    "  parrot: 1\n"
    "Власники: Бондар, Іван, Коваль, Мельник\n"
)


def visit(kind: type[VetVisit] = RoutineVisit, **changes: object) -> VetVisit:
    """Створює візит із заданими змінами для тесту."""
    return kind(
        **{
            "animal": "Рекс",
            "species": "dog",
            "owner": "Коваль",
            "visit_date": date(2026, 3, 14),
            "diagnosis": "Огляд",
            "cost": 700.0,
            **changes,
        }
    )


def csv_row(**changes: object) -> dict[str, object]:
    """Створює рядок CSV із потрібними змінами."""
    return {
        "animal": "Рекс",
        "species": "dog",
        "owner": "Коваль",
        "date": "2026-03-14",
        "diagnosis": "Огляд",
        "cost": "700.0",
        "urgency": "routine",
        **changes,
    }


def write_csv(tmp_path: Path, rows: list[dict[str, object]]) -> Path:
    """Записує тимчасовий CSV із підтримкою ком і переносів у полях."""
    path = tmp_path / "input.csv"
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_properties_and_cost_setter() -> None:
    """Властивості повертають очищені поля, а setter підтримує інваріант."""
    item = visit(animal=" Рекс ", owner=" Коваль ", species=" dog ", diagnosis=" Огляд ")
    assert (item.animal, item.owner, item.species, item.diagnosis) == (
        "Рекс",
        "Коваль",
        "dog",
        "Огляд",
    )
    assert item.visit_date == date(2026, 3, 14)
    item.cost = 800
    assert item.cost == item.final_cost() == 800.0
    with pytest.raises(ValueError, match="cost"):
        item.cost = -1
    assert item.cost == 800.0


@pytest.mark.parametrize("field", ["animal", "species", "owner", "diagnosis", "visit_date"])
def test_read_only_fields(field: str) -> None:
    """Текст і дата не мають публічних setter."""
    with pytest.raises(AttributeError):
        setattr(visit(), field, "нове значення")


@pytest.mark.parametrize("field", ["animal", "species", "owner", "diagnosis"])
@pytest.mark.parametrize("value", ["   ", None])
def test_invalid_text(field: str, value: object) -> None:
    """Модель не приймає порожні рядки та нетекстові значення."""
    with pytest.raises(ValueError, match=field):
        visit(**{field: value})


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "700", 10**400])
def test_invalid_cost(value: object) -> None:
    """Конструктор перевіряє скінченну невід’ємну числову вартість."""
    with pytest.raises(ValueError, match="cost"):
        visit(cost=value)


@pytest.mark.parametrize("value", ["2026-03-14", datetime(2026, 3, 14)])
def test_invalid_date_type(value: object) -> None:
    """Модель приймає дату без часу, а не рядок або datetime."""
    with pytest.raises(ValueError, match="visit_date"):
        visit(visit_date=value)


def test_urgent_surcharge_and_super_validation() -> None:
    """Підтип додає надбавку та використовує перевірки базового конструктора."""
    item = visit(UrgentVisit, cost=400)
    assert item.surcharge == 0.5
    assert item.final_cost() == 600.0
    assert visit(UrgentVisit, cost=400, surcharge=0.25).final_cost() == 500.0
    with pytest.raises(ValueError, match="owner"):
        visit(UrgentVisit, owner="")


@pytest.mark.parametrize("value", [0, -0.5, float("nan"), float("inf"), True, "0.5"])
def test_invalid_surcharge(value: object) -> None:
    """Надбавка має бути скінченним додатним числом."""
    with pytest.raises(ValueError, match="surcharge"):
        visit(UrgentVisit, surcharge=value)


def test_str_repr_equality_and_hash() -> None:
    """Подання й рівність враховують конкретний підтип та його поля."""
    routine = visit()
    urgent = visit(UrgentVisit)
    assert str(routine) == "Рекс (dog), 2026-03-14: 700.00"
    assert str(urgent).endswith("1050.00")
    assert repr(urgent).startswith("UrgentVisit(animal='Рекс', species='dog'")
    assert "surcharge=0.5" in repr(urgent)
    assert routine == visit()
    assert urgent == visit(UrgentVisit)
    assert routine != urgent
    assert routine != visit(owner="Інший власник")
    assert urgent != visit(UrgentVisit, surcharge=0.25)
    assert routine.__eq__(object()) is NotImplemented
    assert routine.__eq__(urgent) is NotImplemented
    with pytest.raises(TypeError):
        hash(routine)


def test_base_final_cost_is_contract() -> None:
    """Базовий клас залишає обчислення остаточної вартості підтипам."""
    with pytest.raises(NotImplementedError):
        visit(VetVisit).final_cost()


def test_frozen_summary() -> None:
    """Dataclass додає рівність, repr і заборону переприсвоєння полів."""
    summary = summarize([visit()])
    assert isinstance(summary, ReportSummary)
    assert summary == summarize([visit()])
    assert repr(summary).startswith("ReportSummary(count=1,")
    assert isinstance(summary.visits_by_species, tuple)
    assert isinstance(summary.owners, tuple)
    with pytest.raises(FrozenInstanceError):
        summary.count = 2
    assert isinstance(hash(summary), int)


@dataclass
class DiscountVisit:
    """Незалежний від VetVisit тип зі структурою Billable."""

    animal: str = "Луна"
    species: str = "cat"
    owner: str = "Мельник"
    visit_date: date = date(2026, 3, 12)
    cost: float = 1200.0

    def final_cost(self) -> float:
        """Повертає вартість після знижки 50 %."""
        return self.cost * 0.5


def test_duck_typing_and_generators() -> None:
    """Аналіз приймає генератор сумісних об’єктів без спадкування від VetVisit."""
    item = DiscountVisit()
    summary = summarize(candidate for candidate in [item])
    assert summary.count == 1
    assert summary.average_cost == 600.0
    assert summary.most_expensive is item
    assert summary.visits_by_species == (("cat", 1),)


def test_selection_uses_final_cost_and_strict_threshold() -> None:
    """Ургентний візит із базою 400 відбирається, а остаточні 500 відсіюються."""
    urgent = visit(UrgentVisit, cost=400)
    boundary = visit(UrgentVisit, cost=400, surcharge=0.25)
    assert select_expensive([visit(cost=500), boundary, urgent]) == [urgent]
    assert select_expensive([boundary], threshold=499.0) == [boundary]


def test_best_visit_ties_and_sorted_key() -> None:
    """За рівних остаточних вартостей порівнює дату, кличку й власника."""
    winner = visit(animal="Альфа", owner="Богдан")
    items = [
        visit(UrgentVisit, cost=400),
        visit(animal="Альфа", owner="Андрій", visit_date=date(2026, 3, 15)),
        visit(animal="Рекс", owner="Андрій"),
        visit(animal="Альфа", owner="Ярина"),
        winner,
    ]
    for ordered in (items, list(reversed(items))):
        assert best_visit(iter(ordered)) is winner
        assert sorted(ordered, key=expensive_first_key)[0] is winner


def test_sample_types_aggregates_and_report() -> None:
    """Приклад містить обидва підтипи та дає точний детермінований звіт."""
    visits = load_visits(SAMPLE)
    assert len(visits) == 6
    assert sum(isinstance(item, UrgentVisit) for item in visits) == 2
    assert visits[1].diagnosis == "отит, хронічний"
    assert visits[3].owner == "Бондар, Іван"
    summary = summarize(visits)
    assert summary.count == 4
    assert summary.average_cost == 900.0
    assert summary.visits_by_species == (("cat", 1), ("dog", 2), ("parrot", 1))
    assert summary.owners == ("Бондар, Іван", "Коваль", "Мельник")
    assert format_report(summary) == EXPECTED
    assert format_report(summarize(reversed(visits))) == EXPECTED


@pytest.mark.parametrize("empty", [True, False])
def test_empty_selection_and_header_only(tmp_path: Path, empty: bool) -> None:
    """Порожній CSV із заголовком і відсіяні записи дають нульовий підсумок."""
    rows = [] if empty else [csv_row(cost="0"), csv_row(cost="500")]
    summary = summarize(load_visits(write_csv(tmp_path, rows)))
    assert summary == ReportSummary(0, 500.0, 0.0, None, (), ())
    assert best_visit([]) is None
    assert format_report(summary) == format_lab06(make_summary([]))


def test_lab06_csv_and_report_compatibility() -> None:
    """Старий CSV без urgency створює планові візити й незмінний текст звіту."""
    old_csv = ROOT / "data" / "input.csv"
    visits = load_visits(old_csv)
    assert all(type(item) is RoutineVisit for item in visits)
    assert format_report(summarize(visits)) == format_lab06(make_summary(load_records(old_csv)))


@pytest.mark.parametrize("urgency", ["", "   ", " ROUTINE ", "URGENT"])
def test_urgency_normalization(tmp_path: Path, urgency: str) -> None:
    """Порожня urgency означає плановий візит, регістр і пробіли нормалізуються."""
    item = load_visits(write_csv(tmp_path, [csv_row(urgency=urgency)]))[0]
    expected = UrgentVisit if urgency.strip().lower() == "urgent" else RoutineVisit
    assert type(item) is expected


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cost", "abc"),
        ("cost", "-1"),
        ("cost", "nan"),
        ("cost", "inf"),
        ("date", "2026-02-30"),
        ("date", "20260314"),
        ("date", "2026-W11-6"),
        ("animal", ""),
        ("species", ""),
        ("owner", ""),
        ("diagnosis", ""),
        ("urgency", "emergency"),
    ],
)
def test_invalid_csv_field(tmp_path: Path, field: str, value: str) -> None:
    """Некоректне поле дає DataError з рядком, назвою та причиною."""
    path = write_csv(tmp_path, [csv_row(), csv_row(**{field: value})])
    with pytest.raises(DataError, match=rf"Рядок 3: .*{field}") as caught:
        load_visits(path)
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "animal,species,owner,date,diagnosis\n",
        ",".join(FIELDS) + ",cost\n",
        ",".join(FIELDS) + ",extra\n",
    ],
)
def test_invalid_csv_header(tmp_path: Path, text: str) -> None:
    """Порожній файл і неправильний набір стовпців відхиляються."""
    path = tmp_path / "bad.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DataError, match="Рядок 1, заголовок") as caught:
        load_visits(path)
    assert caught.value.__cause__ is not None


def test_missing_extra_and_multiline_values(tmp_path: Path) -> None:
    """Перевіряє структуру рядка та фізичну нумерацію після переносу в полі."""
    for row, field in (({"animal": "Рекс"}, "cost"), ({None: ["зайве"]}, "CSV")):
        with pytest.raises(DataError, match=rf"Рядок 2: .*{field}") as caught:
            build_visit(row, 2)
        assert caught.value.__cause__ is not None
    path = write_csv(tmp_path, [csv_row(diagnosis="отит\nхронічний"), csv_row(cost="bad")])
    with pytest.raises(DataError, match="Рядок 4: .*cost"):
        load_visits(path)


@pytest.mark.parametrize("content", [b"\xff", (",".join(FIELDS) + '\n"unclosed').encode()])
def test_broken_csv_and_encoding(tmp_path: Path, content: bytes) -> None:
    """Пошкоджені лапки та UTF-8 дають DataError із причиною."""
    path = tmp_path / "broken.csv"
    path.write_bytes(content)
    with pytest.raises(DataError, match="CSV") as caught:
        load_visits(path)
    assert caught.value.__cause__ is not None


def test_report_writer_closes_on_exception(tmp_path: Path) -> None:
    """Контекст закриває файл і не приховує виняток усередині блоку."""
    output = tmp_path / "nested" / "report.txt"
    writer = ReportWriter(output)
    assert writer.closed
    with pytest.raises(ValueError, match="не відкрито"):
        writer.write("до відкриття")
    with pytest.raises(RuntimeError, match="перевірка"):
        with writer as opened:
            assert opened is writer
            assert not writer.closed
            writer.write("Готово\n")
            raise RuntimeError("перевірка")
    assert writer.closed
    assert output.read_bytes() == "Готово\n".encode()
    with pytest.raises(ValueError, match="не відкрито"):
        writer.write("після закриття")


def test_cli_and_console_entry(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI і встановлена консольна команда записують точний звіт із LF."""
    output = tmp_path / "nested" / "report.txt"
    command = next(iter(entry_points(group="console_scripts", name="kzp-report07")))
    assert command.load() is main
    assert main([str(SAMPLE), str(output)]) == 0
    assert output.read_bytes() == EXPECTED.encode("utf-8")
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""
    write_report(output, "Оновлено\n")
    assert output.read_bytes() == "Оновлено\n".encode()


def test_cli_data_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Помилка даних дає код 2 та українське повідомлення у stderr."""
    path = write_csv(tmp_path, [csv_row(cost="bad")])
    output = tmp_path / "report.txt"
    assert main([str(path), str(output)]) == 2
    assert not output.exists()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Помилка даних: Рядок 2: Поле cost" in captured.err


def test_cli_file_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Помилка файлу дає код 2 та англійське повідомлення у stderr."""
    assert main([str(tmp_path / "missing.csv"), str(tmp_path / "report.txt")]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("File error: ")


def test_cli_import_has_no_side_effects() -> None:
    """Імпорт CLI не запускає парсер аргументів та не друкує повідомлень."""
    result = subprocess.run(
        [sys.executable, "-c", "import kzp_lab07.cli"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout == result.stderr == ""
