"""Car types modelled as a class hierarchy.

A CarType is a *category* of car, not a physical car: the system keeps a shared
pool per type and never assigns a specific vehicle.
"""

from abc import ABC, abstractmethod
from typing import final, override


class CarType(ABC):
    """Abstract car category.

    Value object: two instances of the same subclass are equal and hash the same,
    so they can be used as dictionary keys (Fleet, repository). Subclasses are
    stateless. A new type is a new subclass; type-specific behaviour (pricing,
    cleaning time) can later be added as an overridden method.
    """

    __slots__ = ()

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name used in messages."""

    @final
    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CarType):
            return NotImplemented
        return type(self) is type(other)

    @final
    @override
    def __hash__(self) -> int:
        return hash(type(self))

    @override
    def __repr__(self) -> str:
        return f"{type(self).__name__}()"

    @override
    def __str__(self) -> str:
        return self.name


@final
class Sedan(CarType):
    __slots__ = ()

    @property
    @override
    def name(self) -> str:
        return "Sedan"


@final
class Suv(CarType):
    __slots__ = ()

    @property
    @override
    def name(self) -> str:
        return "SUV"


@final
class Van(CarType):
    __slots__ = ()

    @property
    @override
    def name(self) -> str:
        return "Van"
