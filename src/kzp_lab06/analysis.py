"""Обчислення над записами: відбір, агрегати, унікальні значення."""

from collections import Counter
from math import fsum

THRESHOLD = 500.0


def make_summary(
    records: list[dict[str, object]],
    *metrics: str,
    threshold: float = THRESHOLD,
    **labels: str,
) -> dict[str, object]:
    """Формує підсумок і довільні метрики для відібраних записів."""
    if set(metrics) - {"cost"}:
        raise ValueError("Для сумування підтримується лише числове поле cost")
    selected = [record for record in records if record["cost"] > threshold]
    by_species = Counter(record["species"] for record in selected)
    most_expensive = min(
        selected,
        key=lambda record: (-record["cost"], record["date"], record["animal"], record["owner"]),
        default=None,
    )
    return {
        "threshold": threshold,
        "count": len(selected),
        "by_species": dict(sorted(by_species.items())),
        "owners": {record["owner"] for record in selected},
        "average_cost": fsum(record["cost"] for record in selected) / len(selected)
        if selected
        else 0.0,
        "most_expensive": most_expensive,
        "metrics": {
            metric: fsum(record[metric] for record in selected) for metric in sorted(set(metrics))
        },
        "labels": labels,
    }
