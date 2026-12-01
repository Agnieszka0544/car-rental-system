from typing import override

from car_rental.domain.reservation import Reservation, ReservationId
from car_rental.repository.reservation_repository import ReservationRepository


class InMemoryReservationRepository(ReservationRepository):
    """Reservations in a dict keyed by id: O(1) add, find and remove.

    No persistence: data is lost on restart. Not thread-safe; the system assumes
    a single operator.
    """

    __slots__ = ("_by_id",)

    def __init__(self) -> None:
        self._by_id: dict[ReservationId, Reservation] = {}

    @override
    def add(self, reservation: Reservation) -> None:
        if reservation.id in self._by_id:
            raise ValueError(f"Reservation {reservation.id} is already stored")
        self._by_id[reservation.id] = reservation

    @override
    def find_by_id(self, reservation_id: ReservationId) -> Reservation | None:
        return self._by_id.get(reservation_id)

    @override
    def remove(self, reservation_id: ReservationId) -> None:
        self._by_id.pop(reservation_id, None)
