"""Моделі візитів, структурний контракт і підсумок обробки."""

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol

URGENT_SURCHARGE = 0.5


class Billable(Protocol):
    """Описує властивості й операцію, потрібні модулю analysis."""

    @property
    def animal(self) -> str:
        """Повертає кличку тварини."""
        ...

    @property
    def species(self) -> str:
        """Повертає вид тварини."""
        ...

    @property
    def owner(self) -> str:
        """Повертає власника."""
        ...

    @property
    def visit_date(self) -> date:
        """Повертає дату візиту."""
        ...

    def final_cost(self) -> float:
        """Повертає остаточну вартість візиту."""
        ...


def _is_real_number(value: object) -> bool:
    """Перевіряє скінченне int/float, виключаючи bool і завеликі цілі числа."""
    if not isinstance(value, int | float) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _require_text(name: str, value: str) -> str:
    """Перевіряє непорожній текст і обрізає пробіли."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Поле {name} має бути непорожнім рядком")
    return value.strip()


class VetVisit:
    """Базовий візит зі спільними перевірками та операцією final_cost."""

    def __init__(
        self,
        animal: str,
        species: str,
        owner: str,
        visit_date: date,
        diagnosis: str,
        cost: float,
    ) -> None:
        """Створює візит і перевіряє всі поля."""
        self._animal = _require_text("animal", animal)
        self._species = _require_text("species", species)
        self._owner = _require_text("owner", owner)
        self._diagnosis = _require_text("diagnosis", diagnosis)
        if type(visit_date) is not date:
            raise ValueError("Поле visit_date має бути датою без часу")
        self._visit_date = visit_date
        self.cost = cost

    @property
    def animal(self) -> str:
        """Повертає кличку тварини."""
        return self._animal

    @property
    def species(self) -> str:
        """Повертає вид тварини."""
        return self._species

    @property
    def owner(self) -> str:
        """Повертає власника."""
        return self._owner

    @property
    def diagnosis(self) -> str:
        """Повертає діагноз."""
        return self._diagnosis

    @property
    def visit_date(self) -> date:
        """Повертає дату візиту."""
        return self._visit_date

    @property
    def cost(self) -> float:
        """Повертає базову вартість візиту."""
        return self._cost

    @cost.setter
    def cost(self, value: float) -> None:
        """Встановлює скінченну невід’ємну вартість."""
        if not _is_real_number(value) or value < 0:
            raise ValueError("Поле cost має бути скінченним невід’ємним числом")
        # Присвоєння self.cost тут повторно викликало б setter.
        self._cost = float(value)

    def final_cost(self) -> float:
        """Оголошує операцію остаточної вартості для підтипів."""
        raise NotImplementedError

    def _key(self) -> tuple[object, ...]:
        """Повертає повний стан візиту для порівняння."""
        return (
            self._animal,
            self._species,
            self._owner,
            self._visit_date,
            self._diagnosis,
            self._cost,
        )

    def __str__(self) -> str:
        """Повертає коротке подання для читача."""
        return (
            f"{self.animal} ({self.species}), {self.visit_date.isoformat()}: "
            f"{self.final_cost():.2f}"
        )

    def __repr__(self) -> str:
        """Повертає діагностичне подання з полями підтипу."""
        return (
            f"{type(self).__name__}(animal={self.animal!r}, species={self.species!r}, "
            f"owner={self.owner!r}, visit_date={self.visit_date!r}, "
            f"diagnosis={self.diagnosis!r}, cost={self.cost!r}{self._extra_repr()})"
        )

    def _extra_repr(self) -> str:
        """Повертає додаткові поля підтипу для repr."""
        return ""

    def __eq__(self, other: object) -> bool:
        """Порівнює візити одного конкретного підтипу за повним станом."""
        if not isinstance(other, VetVisit) or type(self) is not type(other):
            return NotImplemented
        return self._key() == other._key()


class RoutineVisit(VetVisit):
    """Плановий візит без надбавки."""

    def final_cost(self) -> float:
        """Повертає базову вартість."""
        return self.cost


class UrgentVisit(VetVisit):
    """Ургентний візит із додатковою надбавкою."""

    def __init__(
        self,
        animal: str,
        species: str,
        owner: str,
        visit_date: date,
        diagnosis: str,
        cost: float,
        surcharge: float = URGENT_SURCHARGE,
    ) -> None:
        """Створює ургентний візит і перевіряє надбавку."""
        super().__init__(animal, species, owner, visit_date, diagnosis, cost)
        if not _is_real_number(surcharge) or surcharge <= 0:
            raise ValueError("Поле surcharge має бути скінченним додатним числом")
        self._surcharge = float(surcharge)

    @property
    def surcharge(self) -> float:
        """Повертає частку надбавки: 0.5 означає +50 %."""
        return self._surcharge

    def final_cost(self) -> float:
        """Повертає вартість із надбавкою."""
        return self.cost * (1 + self.surcharge)

    def _key(self) -> tuple[object, ...]:
        """Додає надбавку до стану для порівняння."""
        return (*super()._key(), self._surcharge)

    def _extra_repr(self) -> str:
        """Додає надбавку до repr."""
        return f", surcharge={self.surcharge!r}"


@dataclass(frozen=True)
class ReportSummary:
    """Підсумок із забороною переприсвоєння полів."""

    count: int
    threshold: float
    average_cost: float
    # Візит має setter, тому не входить у хеш підсумку.
    most_expensive: Billable | None = field(hash=False)
    visits_by_species: tuple[tuple[str, int], ...]
    owners: tuple[str, ...]
