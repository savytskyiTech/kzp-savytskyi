"""Формування та запис текстового звіту."""

from pathlib import Path


def format_report(summary: dict[str, object]) -> str:
    """Форматує підсумок у детермінований текстовий звіт."""
    visit = summary["most_expensive"]
    most_expensive = (
        f"{visit['animal']} ({visit['date'].isoformat()}), {visit['cost']:.2f}"
        if visit
        else "немає"
    )
    lines = [
        f"Візитів (cost > {summary['threshold']:.2f}): {summary['count']}",
        f"Середня вартість: {summary['average_cost']:.2f}",
        f"Найдорожчий візит: {most_expensive}",
        "Візити за видами:",
    ]
    lines.extend(
        f"  {species}: {count}" for species, count in sorted(summary["by_species"].items())
    )
    if not summary["by_species"]:
        lines.append("  немає")
    lines.append(f"Власники: {', '.join(sorted(summary['owners'])) or 'немає'}")
    lines.extend(
        f"{summary['labels'].get(metric, metric)}: {value:.2f}"
        for metric, value in sorted(summary["metrics"].items())
    )
    return "\n".join(lines) + "\n"


def write_report(path: Path, text: str) -> None:
    """Створює каталог і записує звіт у файл UTF-8."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as target:
        target.write(text)
