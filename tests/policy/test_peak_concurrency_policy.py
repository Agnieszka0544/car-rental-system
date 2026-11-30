import random
from datetime import datetime, timedelta

import pytest
from support.builders import ONE_HOUR, at, booking

from car_rental.domain.car_type import Suv
from car_rental.domain.errors import InvalidConfigurationError
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation
from car_rental.policy.peak_concurrency_policy import PeakConcurrencyPolicy

policy = PeakConcurrencyPolicy(ONE_HOUR)


def test_available_when_nothing_is_booked() -> None:
    assert policy.is_available(RentalPeriod.of(at(1), 3), [], capacity=1)


def test_capacity_zero_is_never_available() -> None:
    assert not policy.is_available(RentalPeriod.of(at(1), 3), [], capacity=0)


def test_available_below_capacity() -> None:
    existing = [booking(Suv(), at(1), 3)]

    assert policy.is_available(RentalPeriod.of(at(1), 3), existing, capacity=2)


def test_not_available_when_full_for_the_same_period() -> None:
    existing = [booking(Suv(), at(1), 3), booking(Suv(), at(1), 3)]

    assert not policy.is_available(RentalPeriod.of(at(1), 3), existing, capacity=2)


@pytest.mark.parametrize(
    "requested",
    [
        pytest.param(RentalPeriod.of(at(0, hour=12), 2), id="overlaps start"),
        pytest.param(RentalPeriod.of(at(3), 3), id="overlaps end"),
        pytest.param(RentalPeriod.of(at(2), 1), id="inside existing"),
        pytest.param(RentalPeriod.of(at(0, hour=12), 10), id="covers existing"),
    ],
)
def test_any_overlap_is_rejected_when_the_only_car_is_taken(requested: RentalPeriod) -> None:
    existing = [booking(Suv(), at(1), 3)]  # day 1 10:00 -> day 4 10:00

    assert not policy.is_available(requested, existing, capacity=1)


def test_non_overlapping_requests_are_accepted_beyond_the_count() -> None:
    existing = [booking(Suv(), at(1), 2), booking(Suv(), at(5), 2), booking(Suv(), at(9), 2)]

    assert policy.is_available(RentalPeriod.of(at(20), 2), existing, capacity=1)


def test_accepts_case_that_naive_overlap_count_rejects() -> None:
    # Two cars. Bookings A and B both overlap the request but never each other,
    # so they can share one car; the other car is free for the request.
    a = booking(Suv(), at(1), 2)  # day 1 -> day 3
    b = booking(Suv(), at(5), 2)  # day 5 -> day 7
    requested = RentalPeriod.of(at(2), 4)  # day 2 -> day 6

    assert policy.is_available(requested, [a, b], capacity=2)


def test_rejects_when_peak_really_reaches_capacity() -> None:
    a = booking(Suv(), at(1), 2)  # day 1 -> day 3
    b = booking(Suv(), at(5), 2)  # day 5 -> day 7
    c = booking(Suv(), at(2, hour=12), 2)  # day 2 12:00 -> day 4 12:00, overlaps A
    requested = RentalPeriod.of(at(2), 4)

    assert not policy.is_available(requested, [a, b, c], capacity=2)


# --- turnaround gap: one car, rented until day 1 10:00, gap 1h -> free from 11:00 ---

EARLIER = booking(Suv(), at(0, hour=10), 1)  # day 0 10:00 -> day 1 10:00


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        pytest.param(at(1, hour=10), False, id="10:00 at return"),
        pytest.param(at(1, hour=10, minute=59), False, id="10:59 inside gap"),
        pytest.param(at(1, hour=11), True, id="11:00 gap over"),
    ],
)
def test_turnaround_gap_after_an_earlier_rental(start: datetime, expected: bool) -> None:
    requested = RentalPeriod.of(start, 1)

    assert policy.is_available(requested, [EARLIER], capacity=1) is expected


LATER = booking(Suv(), at(5, hour=10), 1)  # day 5 10:00 -> day 6 10:00


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        pytest.param(at(4, hour=9, minute=30), False, id="ends 30 min before"),
        pytest.param(at(4, hour=9), True, id="ends exactly 1h before"),
    ],
)
def test_turnaround_gap_before_a_later_rental(start: datetime, expected: bool) -> None:
    requested = RentalPeriod.of(start, 1)  # ends one day after start

    assert policy.is_available(requested, [LATER], capacity=1) is expected


def test_zero_gap_allows_back_to_back_rentals() -> None:
    no_gap = PeakConcurrencyPolicy(timedelta(0))

    assert no_gap.is_available(RentalPeriod.of(at(1, hour=10), 1), [EARLIER], capacity=1)


def test_larger_gap_is_respected() -> None:
    two_hours = PeakConcurrencyPolicy(timedelta(hours=2))

    assert not two_hours.is_available(RentalPeriod.of(at(1, hour=11), 1), [EARLIER], capacity=1)
    assert two_hours.is_available(RentalPeriod.of(at(1, hour=12), 1), [EARLIER], capacity=1)


def test_negative_gap_is_invalid_configuration() -> None:
    with pytest.raises(InvalidConfigurationError):
        PeakConcurrencyPolicy(timedelta(minutes=-1))


# --- cross-check against a brute-force count on random data ---


def _brute_force(
    requested: RentalPeriod, existing: list[Reservation], capacity: int, gap: timedelta
) -> bool:
    """Count occupied cars at every moment where the count can increase."""
    window = requested.extended_by(gap)
    occupancies = [r.period.extended_by(gap) for r in existing]
    candidates = [window.start] + [o.start for o in occupancies if window.contains(o.start)]
    peak = max(sum(1 for o in occupancies if o.contains(t)) for t in candidates)
    return peak + 1 <= capacity


@pytest.mark.parametrize("seed", range(200))
def test_matches_brute_force_on_random_bookings(seed: int) -> None:
    rng = random.Random(seed)
    existing = [
        booking(Suv(), at(rng.randint(1, 20), hour=rng.choice([8, 9, 10, 11])), rng.randint(1, 4))
        for _ in range(rng.randint(0, 8))
    ]
    requested = RentalPeriod.of(at(rng.randint(1, 20), hour=rng.choice([9, 10, 11])), 3)
    capacity = rng.randint(1, 4)

    assert policy.is_available(requested, existing, capacity) == _brute_force(
        requested, existing, capacity, ONE_HOUR
    )
