"""Dictionary-backed repository (no persistence)."""

from typing import override

from car_rental.domain.car_type import CarType
from car_rental.domain.reservation import Reservation, ReservationId
from car_rental.repository.reservation_repository import ReservationRepository


class InMemoryReservationRepository(ReservationRepository):
    """Two indexes kept in sync: by id (for cancel) and by car type (for reserve).

    Not thread-safe; the system assumes a single operator.
    """

    __slots__ = ("_by_id", "_by_type")

    def __init__(self) -> None:
        self._by_id: dict[ReservationId, Reservation] = {}
        self._by_type: dict[CarType, dict[ReservationId, Reservation]] = {}

    @override
    def add(self, reservation: Reservation) -> None:
        if reservation.id in self._by_id:
            raise ValueError(f"Reservation {reservation.id} is already stored")
        self._by_id[reservation.id] = reservation
        self._by_type.setdefault(reservation.car_type, {})[reservation.id] = reservation

    @override
    def find_by_id(self, reservation_id: ReservationId) -> Reservation | None:
        return self._by_id.get(reservation_id)

    @override
    def find_by_type(self, car_type: CarType) -> list[Reservation]:
        return list(self._by_type.get(car_type, {}).values())

    @override
    def remove(self, reservation_id: ReservationId) -> None:
        reservation = self._by_id.pop(reservation_id, None)
        if reservation is not None:
            self._by_type[reservation.car_type].pop(reservation_id, None)
