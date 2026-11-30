from abc import ABC, abstractmethod
from collections.abc import Iterable

from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation


class AvailabilityPolicy(ABC):
    """The rule that decides whether one more car of a type can be booked."""

    @abstractmethod
    def is_available(
        self, requested: RentalPeriod, existing: Iterable[Reservation], capacity: int
    ) -> bool:
        """True if one more car can be booked for `requested`.

        `existing` are the reservations of the same car type, `capacity` the
        number of cars of that type.
        """
