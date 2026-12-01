from datetime import datetime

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


class RentalService:
    """Application service: the entry point for reserving and cancelling cars.

    Its collaborators are injected through the constructor. The repository and
    the clock are abstractions; the calendar is a concrete class, because there
    is exactly one availability algorithm.

    The calendar (hourly counters) and the repository (reservations by id) are
    two pieces of state; this service keeps them in sync: a reservation is
    stored only after the calendar accepted it, and it is released from the
    calendar when it is cancelled.

    Not thread-safe: the system is operated by a single person who sends one
    request at a time, so check-then-insert cannot race. If that changes, wrap
    the bodies of `reserve` and `cancel` in one lock.
    """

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
        """Reserve one car of `car_type` from `start` for `days` days.

        `start` must be on a full hour. Raises InvalidReservationError for bad
        input (including a type that is not offered or a period beyond the
        booking horizon) and NoAvailabilityError when no car of the type is free
        for the whole period.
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
        """Cancel a reservation that has not started yet, freeing its car.

        Raises ReservationNotFoundError for unknown or already cancelled ids and
        CancellationNotAllowedError if the reservation has already started.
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
