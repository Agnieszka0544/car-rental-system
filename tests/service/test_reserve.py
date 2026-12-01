from datetime import datetime

import pytest
from support.builders import at, fleet, make_service
from support.fixed_clock import FixedClock

from car_rental.domain.car_type import CarType, Sedan, Suv, Van
from car_rental.domain.errors import InvalidReservationError, NoAvailabilityError
from car_rental.domain.rental_period import RentalPeriod
from car_rental.factory import create_rental_service
from car_rental.repository.in_memory_repository import InMemoryReservationRepository

ALL_TYPES = [
    pytest.param(Sedan(), id="Sedan"),
    pytest.param(Suv(), id="SUV"),
    pytest.param(Van(), id="Van"),
]


# --- R1: reserve a car at a date and time for a number of days ---


def test_returns_reservation_for_requested_type_and_period(clock: FixedClock) -> None:
    service = make_service(clock)

    reservation = service.reserve(Suv(), at(3, hour=14), days=2)

    assert reservation.car_type == Suv()
    assert reservation.period == RentalPeriod(at(3, hour=14), at(5, hour=14))


def test_reservations_get_distinct_ids(clock: FixedClock) -> None:
    service = make_service(clock)

    first = service.reserve(Sedan(), at(1), days=1)
    second = service.reserve(Sedan(), at(1), days=1)

    assert first.id != second.id


@pytest.mark.parametrize("days", [0, -2])
def test_rejects_non_positive_days(clock: FixedClock, days: int) -> None:
    with pytest.raises(InvalidReservationError):
        make_service(clock).reserve(Suv(), at(1), days=days)


def test_rejects_start_in_the_past(clock: FixedClock) -> None:
    clock.set(at(5))

    with pytest.raises(InvalidReservationError):
        make_service(clock).reserve(Suv(), at(4), days=1)


def test_accepts_start_equal_to_now(clock: FixedClock) -> None:
    clock.set(at(5))

    reservation = make_service(clock).reserve(Suv(), at(5), days=1)

    assert reservation.period.start == at(5)


def test_rejects_naive_datetime(clock: FixedClock) -> None:
    with pytest.raises(InvalidReservationError):
        make_service(clock).reserve(Suv(), datetime(2030, 1, 3, 10), days=1)  # noqa: DTZ001


# --- R2: three car types ---


@pytest.mark.parametrize("car_type", ALL_TYPES)
def test_each_type_can_be_reserved(clock: FixedClock, car_type: CarType) -> None:
    reservation = make_service(clock).reserve(car_type, at(1), days=1)

    assert reservation.car_type == car_type


@pytest.mark.parametrize("car_type", ALL_TYPES)
def test_full_type_does_not_block_other_types(clock: FixedClock, car_type: CarType) -> None:
    service = make_service(clock, fleet(sedan=1, suv=1, van=1))
    service.reserve(car_type, at(1), days=3)

    for other in (Sedan(), Suv(), Van()):
        if other != car_type:
            service.reserve(other, at(1), days=3)

    with pytest.raises(NoAvailabilityError):
        service.reserve(car_type, at(1), days=3)


def test_new_instance_of_a_type_counts_against_the_same_pool(clock: FixedClock) -> None:
    service = make_service(clock, fleet(suv=1))
    service.reserve(Suv(), at(1), days=2)

    with pytest.raises(NoAvailabilityError):
        service.reserve(Suv(), at(1), days=2)


def test_rejects_type_that_is_not_offered(clock: FixedClock) -> None:
    service = make_service(clock, {Sedan(): 1, Suv(): 1})

    with pytest.raises(InvalidReservationError):
        service.reserve(Van(), at(1), days=1)


# --- R3: limited number of cars per type ---


@pytest.mark.parametrize("capacity", [1, 2, 3])
def test_rejects_overlapping_request_once_capacity_is_reached(
    clock: FixedClock, capacity: int
) -> None:
    service = make_service(clock, fleet(suv=capacity))
    for _ in range(capacity):
        service.reserve(Suv(), at(1), days=3)

    with pytest.raises(NoAvailabilityError):
        service.reserve(Suv(), at(2), days=1)


def test_capacity_zero_always_rejects(clock: FixedClock) -> None:
    with pytest.raises(NoAvailabilityError):
        make_service(clock, fleet(van=0)).reserve(Van(), at(1), days=1)


def test_accepts_non_overlapping_requests_beyond_the_count(clock: FixedClock) -> None:
    service = make_service(clock, fleet(suv=1))

    reservations = [service.reserve(Suv(), at(1 + 7 * week), days=3) for week in range(5)]

    assert len(reservations) == 5


def test_rejection_leaves_stored_state_unchanged(clock: FixedClock) -> None:
    repository = InMemoryReservationRepository()
    service = make_service(clock, fleet(suv=1), repository=repository)
    kept = service.reserve(Suv(), at(1), days=3)  # day 1 -> day 4 (+1h gap)

    with pytest.raises(NoAvailabilityError):
        service.reserve(Suv(), at(3), days=3)  # day 3 -> day 6

    assert repository.find_by_id(kept.id) == kept
    # Would fail if the rejected request had taken the car from day 4 11:00 onwards.
    service.reserve(Suv(), at(5), days=1)


def test_turnaround_gap_applies_through_the_service(clock: FixedClock) -> None:
    service = make_service(clock, fleet(suv=1))
    service.reserve(Suv(), at(1), days=1)  # returned day 2 10:00, gap 1h

    with pytest.raises(NoAvailabilityError):
        service.reserve(Suv(), at(2, hour=10), days=1)
    service.reserve(Suv(), at(2, hour=11), days=1)


def test_factory_uses_default_fleet_and_one_hour_gap(clock: FixedClock) -> None:
    service = create_rental_service(clock=clock)  # Van capacity 1
    service.reserve(Van(), at(1), days=1)

    with pytest.raises(NoAvailabilityError):
        service.reserve(Van(), at(2, hour=10), days=1)
    service.reserve(Van(), at(2, hour=11), days=1)


# --- whole hours and the booking horizon ---


def test_rejects_start_that_is_not_on_a_full_hour(clock: FixedClock) -> None:
    with pytest.raises(InvalidReservationError, match="full hour"):
        make_service(clock).reserve(Suv(), at(1, hour=10, minute=30), days=1)


def test_accepts_booking_that_ends_at_the_horizon(clock: FixedClock) -> None:
    # Now is day 0 00:00; the horizon is 366 days. Ends day 365 23:00, +1h gap = day 366 00:00.
    reservation = make_service(clock).reserve(Suv(), at(364, hour=23), days=1)

    assert reservation.period.start == at(364, hour=23)


def test_rejects_booking_beyond_the_horizon(clock: FixedClock) -> None:
    with pytest.raises(InvalidReservationError, match="must end by"):
        make_service(clock).reserve(Suv(), at(365, hour=0), days=1)
