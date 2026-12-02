# kzp-python

[![Python checks](https://github.com/<ЛОГІН>/<РЕПОЗИТОРІЙ>/actions/workflows/ci.yml/badge.svg)](https://github.com/<ЛОГІН>/<РЕПОЗИТОРІЙ>/actions/workflows/ci.yml)

Python-лабораторні роботи курсу «Кросплатформні засоби програмування» (НУ «Львівська політехніка»).

| Лаба | Тема | Пакет | Стан |
|------|------|-------|------|
| 6 | Обробка даних засобами Python (CSV, колекції, звіт, CLI) | `kzp_lab06` | каркас |
| 7 | Об'єктно-орієнтована обробка даних (`@property`, `@dataclass`, підтипи) | `kzp_lab07` | — |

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
```

Код завершення CLI: `0` — успіх, `2` — помилка даних (повідомлення в stderr).

## Робочий процес

Issue → гілка → малі коміти → Pull Request (`Closes #N`) → зелений CI → merge.
Гілка `main` змінюється лише через Pull Request; інфраструктурна гілка — `python/infra`.

Звіт про виконання — у [REPORT.md](REPORT.md).
