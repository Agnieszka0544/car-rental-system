from collections.abc import Mapping
from types import MappingProxyType
from typing import override

from car_rental.domain.car_type import CarType
from car_rental.domain.errors import InvalidConfigurationError, InvalidReservationError

type Capacities = Mapping[CarType, int]


class Fleet:
    """How many cars of each type the company owns. Immutable.

    A type without an entry is *not offered*; a type with count 0 is offered
    but never available.
    """

    __slots__ = ("_capacities",)

    def __init__(self, capacities: Capacities) -> None:
        if not isinstance(capacities, Mapping):
            raise InvalidConfigurationError(
                f"Capacities must be a Mapping[CarType, int], got {type(capacities).__name__}"
            )
        copied = dict(capacities)
        for car_type, count in copied.items():
            if not isinstance(car_type, CarType):
                raise InvalidConfigurationError(f"Fleet key must be a CarType, got {car_type!r}")
            # bool is a subclass of int in Python, so it must be excluded explicitly.
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise InvalidConfigurationError(
                    f"Capacity of {car_type} must be a non-negative int, got {count!r}"
                )
        self._capacities: Capacities = MappingProxyType(copied)

    def offers(self, car_type: CarType) -> bool:
        return car_type in self._capacities

    def capacity_of(self, car_type: CarType) -> int:
        if not self.offers(car_type):
            raise InvalidReservationError(f"Car type {car_type} is not offered")
        return self._capacities[car_type]

    @property
    def car_types(self) -> tuple[CarType, ...]:
        return tuple(self._capacities)

    @override
    def __repr__(self) -> str:
        entries = ", ".join(
            f"{car_type.name}: {count}" for car_type, count in self._capacities.items()
        )
        return f"Fleet({{{entries}}})"
