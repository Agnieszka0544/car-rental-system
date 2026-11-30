"""Peak-overlap availability check with a turnaround gap (architecture plan §4)."""

from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import override

from car_rental.domain.errors import InvalidConfigurationError
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation
from car_rental.policy.availability_policy import AvailabilityPolicy


class PeakConcurrencyPolicy(AvailabilityPolicy):
    """Accept a request if, at every moment of it, a car of the type is still free.

    Each reservation *occupies* a car for [start, end + turnaround_gap). The
    policy finds the highest number of occupied cars at any single moment
    inside the requested window (the peak) with a sweep line, and accepts if
    peak + 1 <= capacity.

    Counting every overlapping reservation would be wrong: two reservations
    can both overlap the request without overlapping each other, and then
    they can use the same car one after the other.
    """

    __slots__ = ("_turnaround_gap",)

    def __init__(self, turnaround_gap: timedelta) -> None:
        if turnaround_gap < timedelta(0):
            raise InvalidConfigurationError(
                f"Turnaround gap must not be negative, got {turnaround_gap}"
            )
        self._turnaround_gap = turnaround_gap

    @property
    def turnaround_gap(self) -> timedelta:
        return self._turnaround_gap

    @override
    def is_available(
        self, requested: RentalPeriod, existing: Iterable[Reservation], capacity: int
    ) -> bool:
        if capacity <= 0:
            return False

        window = self._occupancy(requested)
        overlapping = [
            occupancy
            for reservation in existing
            if (occupancy := self._occupancy(reservation.period)).overlaps(window)
        ]

        # Fast path: even if all of them overlap each other, one car is still free.
        if len(overlapping) < capacity:
            return True

        return self._peak_in_window(overlapping, window) + 1 <= capacity

    def _occupancy(self, period: RentalPeriod) -> RentalPeriod:
        return period.extended_by(self._turnaround_gap)

    @staticmethod
    def _peak_in_window(occupancies: list[RentalPeriod], window: RentalPeriod) -> int:
        events: list[tuple[datetime, int]] = []
        for occupancy in occupancies:
            events.append((max(occupancy.start, window.start), +1))
            events.append((min(occupancy.end, window.end), -1))

        # Tuples sort by (time, delta), so at equal times -1 comes before +1:
        # a car freed at T can be taken again at T (half-open intervals).
        events.sort()

        in_use = peak = 0
        for _, delta in events:
            in_use += delta
            peak = max(peak, in_use)
        return peak
