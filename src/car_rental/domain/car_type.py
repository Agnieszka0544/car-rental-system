"""Car types: categories of car, not physical vehicles."""

from abc import ABC, abstractmethod
from typing import final, override


class CarType(ABC):
    """Car category; instances of the same subclass are equal."""

    __slots__ = ()

    @property
    @abstractmethod
    def name(self) -> str:
        """Display name."""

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
