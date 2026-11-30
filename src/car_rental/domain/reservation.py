"""Reservation entity and its identifier."""

import uuid
from dataclasses import dataclass
from typing import override

from car_rental.domain.car_type import CarType
from car_rental.domain.rental_period import RentalPeriod


@dataclass(frozen=True, slots=True)
class ReservationId:
    """Opaque reservation identifier (time-ordered UUIDv7)."""

    value: uuid.UUID

    @classmethod
    def new(cls) -> ReservationId:
        return cls(uuid.uuid7())

    @override
    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True, slots=True)
class Reservation:
    """A confirmed booking of one car of `car_type` for `period`. Immutable."""

    id: ReservationId
    car_type: CarType
    period: RentalPeriod
