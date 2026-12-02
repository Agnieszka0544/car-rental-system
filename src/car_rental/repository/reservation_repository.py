from abc import ABC, abstractmethod

from car_rental.domain.reservation import Reservation, ReservationId


class ReservationRepository(ABC):
    """Storage port for reservations; the service depends only on this interface.

    It stores reservations by id so they can be cancelled. Availability is not
    computed from it; the AvailabilityCalendar keeps the hourly counters.
    """

    __slots__ = ()

    @abstractmethod
    def add(self, reservation: Reservation) -> None:
        """Store a new reservation. Adding an id that already exists is a programming error."""

    @abstractmethod
    def find_by_id(self, reservation_id: ReservationId) -> Reservation | None: ...

    @abstractmethod
    def remove(self, reservation_id: ReservationId) -> None:
        """Delete the reservation if present; unknown ids are ignored."""
