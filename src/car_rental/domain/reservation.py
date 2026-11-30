import uuid
from dataclasses import dataclass
from typing import Self, override

from car_rental.domain.car_type import CarType
from car_rental.domain.rental_period import RentalPeriod


@dataclass(frozen=True, slots=True)
class ReservationId:
    """Opaque reservation identifier (time-ordered UUIDv7). Value object."""

    value: uuid.UUID

    @classmethod
    def new(cls) -> Self:
        return cls(uuid.uuid7())

    @override
    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True, slots=True, eq=False)
class Reservation:
    """A confirmed booking of one car of `car_type` for `period`.

    Entity: its identity is its id, so equality and hashing use only the id.
    Immutable after creation.
    """

    id: ReservationId
    car_type: CarType
    period: RentalPeriod

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Reservation):
            return NotImplemented
        return self.id == other.id

    @override
    def __hash__(self) -> int:
        return hash(self.id)
