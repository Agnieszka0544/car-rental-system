from abc import ABC, abstractmethod

from car_rental.domain.car_type import CarType
from car_rental.domain.reservation import Reservation, ReservationId


class ReservationRepository(ABC):
    """Storage port for reservations; the service depends only on this interface."""

    @abstractmethod
    def add(self, reservation: Reservation) -> None:
        """Store a new reservation. Adding an id that already exists is a programming error."""

    @abstractmethod
    def find_by_id(self, reservation_id: ReservationId) -> Reservation | None: ...

    @abstractmethod
    def find_by_type(self, car_type: CarType) -> list[Reservation]:
        """All stored reservations of `car_type`, as a new list."""

    @abstractmethod
    def remove(self, reservation_id: ReservationId) -> None:
        """Delete the reservation if present; unknown ids are ignored."""
