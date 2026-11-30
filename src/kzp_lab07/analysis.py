"""Відбір і обчислення через контракт Billable."""

from collections import Counter
from collections.abc import Iterable
from datetime import date
from math import fsum

from .models import Billable, ReportSummary

DEFAULT_THRESHOLD = 500.0


def expensive_first_key(visit: Billable) -> tuple[float, date, str, str]:
    """Порівнює вартість, дату, кличку та власника за правилами варіанта."""
    return (-visit.final_cost(), visit.visit_date, visit.animal, visit.owner)


def select_expensive(
    visits: Iterable[Billable], threshold: float = DEFAULT_THRESHOLD
) -> list[Billable]:
    """Відбирає візити з остаточною вартістю строго більшою за поріг."""
    return [visit for visit in visits if visit.final_cost() > threshold]


def best_visit(visits: Iterable[Billable]) -> Billable | None:
    """Повертає найдорожчий візит або None для порожнього входу."""
    return min(visits, key=expensive_first_key, default=None)


def summarize(visits: Iterable[Billable], threshold: float = DEFAULT_THRESHOLD) -> ReportSummary:
    """Будує підсумок відібраних візитів без перевірок конкретних підтипів."""
    selected = select_expensive(visits, threshold)
    total = fsum(visit.final_cost() for visit in selected)
    by_species = Counter(visit.species for visit in selected)
    return ReportSummary(
        count=len(selected),
        threshold=threshold,
        average_cost=total / len(selected) if selected else 0.0,
        most_expensive=best_visit(selected),
        visits_by_species=tuple(sorted(by_species.items())),
        owners=tuple(sorted({visit.owner for visit in selected})),
    )
