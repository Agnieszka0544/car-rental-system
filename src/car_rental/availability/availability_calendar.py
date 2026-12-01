from datetime import UTC, datetime, timedelta
from typing import Final, final

from car_rental.availability.hourly_slot_counter import HourlySlotCounter
from car_rental.domain.car_type import CarType
from car_rental.domain.errors import (
    InvalidConfigurationError,
    InvalidReservationError,
    NoAvailabilityError,
)
from car_rental.domain.fleet import Fleet
from car_rental.domain.rental_period import RentalPeriod

# 366 days of hours: the rolling horizon always covers a full year, leap year included.
HORIZON_HOURS: Final = 366 * 24

ONE_HOUR: Final = timedelta(hours=1)
_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)


@final
class AvailabilityCalendar:
    """Decides and records how many cars of each type are busy in every hour.

    A reservation occupies a car for [start, end + turnaround_gap). Occupancy is
    counted per whole hour, in one HourlySlotCounter per car type, over a rolling
    horizon of HORIZON_HOURS that starts at the current hour.

    `book` accepts a period if the busiest hour it covers still has a free car
    (peak + 1 <= capacity) and then increments those hours; `release` decrements
    them again. Starts and the gap are whole hours, so the counters give the
    exact peak concurrency: two bookings that never overlap each other can share
    one car even if both overlap the request.

    `now` is passed in rather than read from a clock, so the calendar stays a
    deterministic data structure; the service owns the clock.
    """

    __slots__ = ("_capacities", "_counters", "_gap_hours")

    def __init__(self, fleet: Fleet, turnaround_gap: timedelta) -> None:
        if turnaround_gap < timedelta(0) or turnaround_gap % ONE_HOUR:
            raise InvalidConfigurationError(
                f"Turnaround gap must be a non-negative whole number of hours, got {turnaround_gap}"
            )
        capacities = {car_type: fleet.capacity_of(car_type) for car_type in fleet.car_types}
        for car_type, capacity in capacities.items():
            if capacity > HourlySlotCounter.MAX_COUNT:
                raise InvalidConfigurationError(
                    f"Capacity of {car_type} must not exceed {HourlySlotCounter.MAX_COUNT}, "
                    f"got {capacity}"
                )
        self._capacities = capacities
        self._counters = {car_type: HourlySlotCounter(HORIZON_HOURS) for car_type in capacities}
        self._gap_hours = turnaround_gap // ONE_HOUR

    @property
    def turnaround_gap(self) -> timedelta:
        return self._gap_hours * ONE_HOUR

    def book(self, car_type: CarType, period: RentalPeriod, now: datetime) -> None:
        """Occupy one car of `car_type` for `period` plus the turnaround gap.

        Raises InvalidReservationError if the type is not offered, the start is
        not on a full hour or before the current hour, or the occupancy ends
        after the horizon; NoAvailabilityError if a car is not free for every
        hour of it. Nothing changes when an error is raised.
        """
        counter = self._counter_for(car_type)
        now_hour = _hour_of(now)
        counter.advance_to(now_hour)

        start, end = self._occupied_hours(period)
        if start < now_hour:
            raise InvalidReservationError(f"Start {period.start} is before the current hour")
        horizon_end = now_hour + HORIZON_HOURS
        if end > horizon_end:
            raise InvalidReservationError(
                f"Reservations, including the turnaround gap, must end by "
                f"{_instant_of(horizon_end)}; this one ends at {_instant_of(end)}"
            )
        if counter.peak(start, end) + 1 > self._capacities[car_type]:
            raise NoAvailabilityError(
                f"No {car_type} available from {period.start} to {period.end}"
            )
        counter.increment(start, end)

    def release(self, car_type: CarType, period: RentalPeriod, now: datetime) -> None:
        """Free the car occupied by an earlier `book` of the same period.

        Only for periods that have not started yet; their hours are still
        inside the window.
        """
        counter = self._counter_for(car_type)
        counter.advance_to(_hour_of(now))
        counter.decrement(*self._occupied_hours(period))

    def _counter_for(self, car_type: CarType) -> HourlySlotCounter:
        counter = self._counters.get(car_type)
        if counter is None:
            raise InvalidReservationError(f"Car type {car_type} is not offered")
        return counter

    def _occupied_hours(self, period: RentalPeriod) -> tuple[int, int]:
        if (period.start - _EPOCH) % ONE_HOUR:
            raise InvalidReservationError(f"Start {period.start} must be on a full hour")
        # end = start + whole days, so it is on a full hour too.
        return _hour_of(period.start), _hour_of(period.end) + self._gap_hours


def _hour_of(instant: datetime) -> int:
    """Whole hours since the Unix epoch, rounded down."""
    return (instant - _EPOCH) // ONE_HOUR


def _instant_of(hour: int) -> datetime:
    return _EPOCH + hour * ONE_HOUR
