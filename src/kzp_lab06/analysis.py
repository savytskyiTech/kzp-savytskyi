"""Обчислення над записами: відбір, агрегати, унікальні значення."""


def make_summary(
    records: list[dict[str, object]],
    *metrics: str,
    **labels: str,
) -> dict[str, object]:
    """Формує підсумок і довільні метрики для відібраних записів."""
    # TODO (Issue "Аналіз"): відбір за правилом варіанта, множина, словник агрегатів,
    # типовий параметр, *metrics і **labels. Порядок ключів має бути детермінованим.
    raise NotImplementedError
