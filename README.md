# kzp-python

[![Python checks](https://github.com/savytskyiTech/kzp-savytskyi/actions/workflows/ci.yml/badge.svg)](https://github.com/savytskyiTech/kzp-savytskyi/actions/workflows/ci.yml)

Python-лабораторні роботи курсу «Кросплатформні засоби програмування» (НУ «Львівська політехніка»).

| Лаба | Тема | Пакет | Стан |
|------|------|-------|------|
| 6 | Обробка даних засобами Python (CSV, колекції, звіт, CLI) | `kzp_lab06` | реалізовано |
| 7 | Об'єктно-орієнтована обробка даних (`@property`, `@dataclass`, підтипи) | `kzp_lab07` | реалізовано |

Варіант: 21 · Предметна область: ветеринарна клініка · Python 3.11+

## Структура

```text
src/kzp_lab06/
├── __init__.py    # публічний API
├── analysis.py    # обчислення над записами
├── cli.py         # аргументи та код завершення
├── errors.py      # DataError
├── loader.py      # CSV → записи
└── reporting.py   # текстовий звіт
tests/             # pytest
data/              # вхідні CSV варіанта
reports/           # вихідні звіти (не комітяться)
```

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"

python -m pytest
ruff check .
ruff format --check .
python -m build --wheel

python -m kzp_lab06.cli data/input.csv reports/summary.txt
# або після встановлення:
kzp-report data/input.csv reports/summary.txt
```

Заголовок CSV: `animal,species,owner,date,diagnosis,cost`; порядок стовпців довільний.
Дата — `YYYY-MM-DD`, вартість — скінченний невід’ємний `float` із десятковою крапкою.
У `data/input.csv` є 6 прикладів, зокрема коми в лапках і візит вартістю рівно `500.0`.

Звіт охоплює лише візити з `cost > 500.0`. Поріг — константа `THRESHOLD` модуля
`analysis`, яка є типовим значенням параметра `threshold` у `make_summary`.
За рівної максимальної вартості обирається найраніша дата, потім кличка та власник
за алфавітом. Порожній відбір дає нульові показники та «немає» для відсутніх значень.

Приклад додаткової метрики й підпису (через Python API):

```python
from pathlib import Path

from kzp_lab06.analysis import make_summary
from kzp_lab06.loader import load_records
from kzp_lab06.reporting import format_report

records = load_records(Path("data/input.csv"))
summary = make_summary(records, "cost", cost="Загальна вартість")
print(format_report(summary), end="")
```

Код завершення CLI: `0` — успіх, `2` — помилка. Помилки даних виводяться українською
з номером рядка та полем, помилки файлової системи — англійською; обидва види йдуть
у `stderr` без traceback.

Ручний запуск CI через GitHub CLI:

```bash
gh api --method POST repos/savytskyiTech/kzp-savytskyi/actions/workflows/ci.yml/dispatches -f ref=lab06/vet-clinic
```

## Робочий процес

Issue → гілка → малі коміти → Pull Request (`Closes #N`) → зелений CI → merge.
Гілка `main` змінюється лише через Pull Request; інфраструктурна гілка — `python/infra`.

## Лабораторна № 7

`kzp_lab07` використовує моделі `VetVisit`, `RoutineVisit`, `UrgentVisit`,
контракт `Billable` та `ReportSummary` із `@dataclass(frozen=True)`.
Завантажувач створює об’єкти, analysis працює через `final_cost()`,
а `ReportWriter` керує відкриттям і закриттям файлу.

```bash
kzp-report07 data/input_lab07.csv reports/summary_lab07.txt
# або:
python -m kzp_lab07.cli data/input_lab07.csv reports/summary_lab07.txt
```

Необов’язковий стовпець `urgency` приймає `routine` або `urgent`.
Відсутній або порожній стовпець означає плановий візит; ургентна надбавка — 50 %.
Поріг `500.0` застосовується до остаточної вартості. Старий CSV також підтримується.

Звіти: [ЛР № 6](REPORT.md), [ЛР № 7](REPORT_LAB07.md).
