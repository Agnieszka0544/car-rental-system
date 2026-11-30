from datetime import datetime

from car_rental.clock.clock import Clock
from car_rental.domain.car_type import CarType
from car_rental.domain.errors import (
    CancellationNotAllowedError,
    InvalidReservationError,
    NoAvailabilityError,
    ReservationNotFoundError,
)
from car_rental.domain.fleet import Fleet
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation, ReservationId
from car_rental.policy.availability_policy import AvailabilityPolicy
from car_rental.repository.reservation_repository import ReservationRepository


class RentalService:
    """Application service: the entry point for reserving and cancelling cars.

    Depends only on abstractions (repository, policy, clock), injected through
    the constructor.

    Not thread-safe: the system is operated by a single person who sends one
    request at a time, so check-then-insert cannot race. If that changes, wrap
    the bodies of `reserve` and `cancel` in one lock.
    """

    __slots__ = ("_clock", "_fleet", "_policy", "_repository")

    def __init__(
        self,
        fleet: Fleet,
        repository: ReservationRepository,
        policy: AvailabilityPolicy,
        clock: Clock,
    ) -> None:
        self._fleet = fleet
        self._repository = repository
        self._policy = policy
        self._clock = clock

    def reserve(self, car_type: CarType, start: datetime, days: int) -> Reservation:
        """Reserve one car of `car_type` from `start` for `days` days.

        Raises InvalidReservationError for bad input and NoAvailabilityError when
        no car of the type is free for the whole period.
        """
        if not self._fleet.offers(car_type):
            raise InvalidReservationError(f"Car type {car_type} is not offered")

        period = RentalPeriod.of(start, days)
        now = self._clock.now()
        if period.start < now:
            raise InvalidReservationError(f"Start {period.start} is in the past (now is {now})")

        existing = self._repository.find_by_type(car_type)
        capacity = self._fleet.capacity_of(car_type)
        if not self._policy.is_available(period, existing, capacity):
            raise NoAvailabilityError(
                f"No {car_type} available from {period.start} to {period.end}"
            )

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

        self._repository.remove(reservation_id)
