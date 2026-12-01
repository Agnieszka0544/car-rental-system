import random
from collections import Counter
from datetime import datetime, timedelta

import pytest
from support.builders import BASE, ONE_HOUR, at

from car_rental.availability.availability_calendar import HORIZON_HOURS, AvailabilityCalendar
from car_rental.availability.hourly_slot_counter import HourlySlotCounter
from car_rental.domain.car_type import Suv, Van
from car_rental.domain.errors import (
    InvalidConfigurationError,
    InvalidReservationError,
    NoAvailabilityError,
)
from car_rental.domain.fleet import Fleet
from car_rental.domain.rental_period import RentalPeriod

NOW = at(0, hour=0)


def make_calendar(capacity: int = 1, gap: timedelta = ONE_HOUR) -> AvailabilityCalendar:
    return AvailabilityCalendar(Fleet({Suv(): capacity}), gap)


def book(calendar: AvailabilityCalendar, start: datetime, days: int, now: datetime = NOW) -> None:
    calendar.book(Suv(), RentalPeriod.of(start, days), now)


def try_book(calendar: AvailabilityCalendar, period: RentalPeriod) -> bool:
    """Book `period` if possible; False only for NoAvailabilityError."""
    try:
        calendar.book(Suv(), period, NOW)
    except NoAvailabilityError:
        return False
    return True


def is_bookable(calendar: AvailabilityCalendar, start: datetime, days: int) -> bool:
    return try_book(calendar, RentalPeriod.of(start, days))


# --- capacity ---


def test_accepts_when_nothing_is_booked() -> None:
    assert is_bookable(make_calendar(), at(1), 3)


def test_capacity_zero_is_never_available() -> None:
    assert not is_bookable(make_calendar(capacity=0), at(1), 3)


def test_accepts_below_capacity() -> None:
    calendar = make_calendar(capacity=2)
    book(calendar, at(1), 3)

    assert is_bookable(calendar, at(1), 3)


def test_rejects_when_full_for_the_same_period() -> None:
    calendar = make_calendar(capacity=2)
    book(calendar, at(1), 3)
    book(calendar, at(1), 3)

    assert not is_bookable(calendar, at(1), 3)


@pytest.mark.parametrize(
    ("start", "days"),
    [
        pytest.param(at(0, hour=12), 2, id="overlaps start"),
        pytest.param(at(3), 3, id="overlaps end"),
        pytest.param(at(2), 1, id="inside existing"),
        pytest.param(at(0, hour=12), 10, id="covers existing"),
    ],
)
def test_any_overlap_is_rejected_when_the_only_car_is_taken(start: datetime, days: int) -> None:
    calendar = make_calendar()
    book(calendar, at(1), 3)  # day 1 10:00 -> day 4 10:00 (+1h gap)

    assert not is_bookable(calendar, start, days)


def test_non_overlapping_requests_are_accepted_beyond_the_count() -> None:
    calendar = make_calendar()
    for day in (1, 5, 9):
        book(calendar, at(day), 2)

    assert is_bookable(calendar, at(20), 2)


def test_accepts_case_that_naive_overlap_count_rejects() -> None:
    # Two cars. Bookings A and B both overlap the request but never each other,
    # so they can share one car; the other car is free for the request.
    calendar = make_calendar(capacity=2)
    book(calendar, at(1), 2)  # A: day 1 -> day 3
    book(calendar, at(5), 2)  # B: day 5 -> day 7

    assert is_bookable(calendar, at(2), 4)  # day 2 -> day 6


def test_rejects_when_peak_really_reaches_capacity() -> None:
    calendar = make_calendar(capacity=2)
    book(calendar, at(1), 2)  # day 1 -> day 3
    book(calendar, at(5), 2)  # day 5 -> day 7
    book(calendar, at(2, hour=12), 2)  # day 2 12:00 -> day 4 12:00, overlaps the first

    assert not is_bookable(calendar, at(2), 4)


def test_rejected_request_leaves_the_counters_unchanged() -> None:
    calendar = make_calendar()
    book(calendar, at(1), 3)  # day 1 -> day 4 11:00
    assert not is_bookable(calendar, at(3), 3)  # day 3 -> day 6 11:00

    # Would fail if the rejected request had incremented day 4 11:00 onwards.
    assert is_bookable(calendar, at(5), 1)


def test_release_frees_the_car() -> None:
    calendar = make_calendar()
    period = RentalPeriod.of(at(1), 3)
    calendar.book(Suv(), period, NOW)

    calendar.release(Suv(), period, NOW)

    assert is_bookable(calendar, at(2), 1)


def test_type_that_is_not_offered_is_rejected() -> None:
    with pytest.raises(InvalidReservationError, match="not offered"):
        make_calendar().book(Van(), RentalPeriod.of(at(1), 1), NOW)


def test_start_before_the_current_hour_is_rejected() -> None:
    with pytest.raises(InvalidReservationError, match="before the current hour"):
        book(make_calendar(), at(1), 1, now=at(2))


# --- whole hours ---


@pytest.mark.parametrize(
    "start",
    [
        pytest.param(at(1, hour=10, minute=59), id="minutes"),
        pytest.param(at(1) + timedelta(seconds=1), id="seconds"),
        pytest.param(at(1) + timedelta(microseconds=1), id="microseconds"),
    ],
)
def test_start_must_be_on_a_full_hour(start: datetime) -> None:
    with pytest.raises(InvalidReservationError, match="full hour"):
        book(make_calendar(), start, 1)


# --- turnaround gap: one car, rented until day 1 10:00, gap 1h -> free from 11:00 ---


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        pytest.param(at(1, hour=10), False, id="10:00 at return"),
        pytest.param(at(1, hour=11), True, id="11:00 gap over"),
    ],
)
def test_turnaround_gap_after_an_earlier_rental(start: datetime, expected: bool) -> None:
    calendar = make_calendar()
    book(calendar, at(0, hour=10), 1)  # day 0 10:00 -> day 1 10:00

    assert is_bookable(calendar, start, 1) is expected


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        pytest.param(at(4, hour=10), False, id="ends at the later start"),
        pytest.param(at(4, hour=9), True, id="ends exactly 1h before"),
    ],
)
def test_turnaround_gap_before_a_later_rental(start: datetime, expected: bool) -> None:
    calendar = make_calendar()
    book(calendar, at(5, hour=10), 1)  # day 5 10:00 -> day 6 10:00

    assert is_bookable(calendar, start, 1) is expected


def test_zero_gap_allows_back_to_back_rentals() -> None:
    calendar = make_calendar(gap=timedelta(0))
    book(calendar, at(0, hour=10), 1)

    assert is_bookable(calendar, at(1, hour=10), 1)


def test_larger_gap_is_respected() -> None:
    calendar = make_calendar(gap=timedelta(hours=2))
    book(calendar, at(0, hour=10), 1)

    assert not is_bookable(calendar, at(1, hour=11), 1)
    assert is_bookable(calendar, at(1, hour=12), 1)


def test_turnaround_gap_is_exposed() -> None:
    assert make_calendar(gap=timedelta(hours=3)).turnaround_gap == timedelta(hours=3)


@pytest.mark.parametrize(
    "gap",
    [
        pytest.param(timedelta(hours=-1), id="negative"),
        pytest.param(timedelta(minutes=30), id="30 min"),
        pytest.param(timedelta(minutes=90), id="90 min"),
    ],
)
def test_gap_must_be_a_non_negative_whole_number_of_hours(gap: timedelta) -> None:
    with pytest.raises(InvalidConfigurationError, match="whole number of hours"):
        make_calendar(gap=gap)


def test_capacity_above_the_counter_limit_is_invalid_configuration() -> None:
    with pytest.raises(InvalidConfigurationError, match="must not exceed"):
        make_calendar(capacity=HourlySlotCounter.MAX_COUNT + 1)


# --- rolling horizon ---


def test_horizon_covers_a_leap_year() -> None:
    assert HORIZON_HOURS == 366 * 24 == 8784


def test_occupancy_may_end_exactly_at_the_horizon() -> None:
    # 365 days + 1h gap = 8761h, so a start 23h after now ends exactly at the horizon.
    assert is_bookable(make_calendar(), NOW + 23 * ONE_HOUR, 365)


def test_occupancy_ending_after_the_horizon_is_rejected() -> None:
    with pytest.raises(InvalidReservationError, match="must end by"):
        book(make_calendar(), NOW + 24 * ONE_HOUR, 365)


def test_full_year_with_a_one_day_gap_fits() -> None:
    assert is_bookable(make_calendar(gap=timedelta(days=1)), NOW, 365)


def test_slots_are_reused_when_the_clock_moves_on() -> None:
    calendar = make_calendar()
    book(calendar, at(1), 3)
    a_horizon_later = HORIZON_HOURS * ONE_HOUR

    # The same ring slots as the first booking, a whole horizon later.
    book(calendar, at(1) + a_horizon_later, 3, now=NOW + a_horizon_later)


def test_release_after_the_clock_moved_still_frees_the_car() -> None:
    calendar = make_calendar()
    period = RentalPeriod.of(at(5), 3)
    calendar.book(Suv(), period, NOW)

    calendar.release(Suv(), period, at(3))

    book(calendar, at(5), 3, now=at(3))


# --- cross-check against a brute-force count per hour ---


def _hours(period: RentalPeriod, gap_hours: int) -> range:
    return range((period.start - BASE) // ONE_HOUR, (period.end - BASE) // ONE_HOUR + gap_hours)


def _oracle(booked: list[RentalPeriod], requested: RentalPeriod, capacity: int) -> bool:
    busy = Counter(hour for period in booked for hour in _hours(period, 1))
    return max(busy[hour] for hour in _hours(requested, 1)) + 1 <= capacity


@pytest.mark.parametrize("seed", range(200))
def test_matches_brute_force_on_random_bookings_and_cancellations(seed: int) -> None:
    rng = random.Random(seed)
    capacity = rng.randint(1, 3)
    calendar = make_calendar(capacity)
    booked: list[RentalPeriod] = []

    for _ in range(12):
        if booked and rng.random() < 0.2:
            cancelled = booked.pop(rng.randrange(len(booked)))
            calendar.release(Suv(), cancelled, NOW)
            continue
        requested = RentalPeriod.of(
            at(rng.randint(1, 20), hour=rng.randint(0, 23)), rng.randint(1, 4)
        )
        expected = _oracle(booked, requested, capacity)

        accepted = try_book(calendar, requested)

        assert accepted is expected
        if accepted:
            booked.append(requested)
