from datetime import datetime
from typing import final

from car_rental.availability.availability_calendar import AvailabilityCalendar
from car_rental.clock.clock import Clock
from car_rental.domain.car_type import CarType
from car_rental.domain.errors import (
    CancellationNotAllowedError,
    InvalidReservationError,
    ReservationNotFoundError,
)
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation, ReservationId
from car_rental.repository.reservation_repository import ReservationRepository


@final
class RentalService:
    """Reserves and cancels cars, keeping the calendar and the repository in sync."""

    __slots__ = ("_calendar", "_clock", "_repository")

    def __init__(
        self,
        repository: ReservationRepository,
        calendar: AvailabilityCalendar,
        clock: Clock,
    ) -> None:
        self._repository = repository
        self._calendar = calendar
        self._clock = clock

    def reserve(self, car_type: CarType, start: datetime, days: int) -> Reservation:
        """Reserve one car from `start` (a full hour) for `days` days.

        Raises InvalidReservationError or NoAvailabilityError.
        """
        period = RentalPeriod.of(start, days)
        now = self._clock.now()
        if period.start < now:
            raise InvalidReservationError(f"Start {period.start} is in the past (now is {now})")

        self._calendar.book(car_type, period, now)

        reservation = Reservation(ReservationId.new(), car_type, period)
        self._repository.add(reservation)
        return reservation

    def cancel(self, reservation_id: ReservationId) -> None:
        """Cancel a reservation that has not started yet.

        Raises ReservationNotFoundError or CancellationNotAllowedError.
        """
        reservation = self._repository.find_by_id(reservation_id)
        if reservation is None:
            raise ReservationNotFoundError(f"Reservation {reservation_id} does not exist")

        now = self._clock.now()
        if reservation.period.start <= now:
            raise CancellationNotAllowedError(
                f"Reservation {reservation_id} started at {reservation.period.start} "
                f"and can no longer be cancelled (now is {now})"
            )

        self._calendar.release(reservation.car_type, reservation.period, now)
        self._repository.remove(reservation_id)
