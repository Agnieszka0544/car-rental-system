from datetime import datetime

import pytest
from support.builders import at, fleet, make_service
from support.fixed_clock import FixedClock

from car_rental.domain.car_type import Sedan, Suv
from car_rental.domain.errors import (
    CancellationNotAllowedError,
    NoAvailabilityError,
    ReservationNotFoundError,
)
from car_rental.domain.reservation import ReservationId
from car_rental.repository.in_memory_repository import InMemoryReservationRepository


def test_cancel_frees_capacity(clock: FixedClock) -> None:
    service = make_service(clock, fleet(suv=1))
    reservation = service.reserve(Suv(), at(1), days=3)
    with pytest.raises(NoAvailabilityError):
        service.reserve(Suv(), at(2), days=1)

    service.cancel(reservation.id)

    assert service.reserve(Suv(), at(2), days=1).car_type == Suv()


def test_cancel_frees_capacity_after_the_clock_moved(clock: FixedClock) -> None:
    service = make_service(clock, fleet(suv=1))
    reservation = service.reserve(Suv(), at(5), days=3)
    clock.set(at(3))

    service.cancel(reservation.id)

    assert service.reserve(Suv(), at(5), days=3).car_type == Suv()


def test_cancel_removes_the_reservation(clock: FixedClock) -> None:
    repository = InMemoryReservationRepository()
    service = make_service(clock, repository=repository)
    reservation = service.reserve(Suv(), at(1), days=3)

    service.cancel(reservation.id)

    assert repository.find_by_id(reservation.id) is None


def test_unknown_id_is_not_found(clock: FixedClock) -> None:
    with pytest.raises(ReservationNotFoundError):
        make_service(clock).cancel(ReservationId.new())


def test_cancelling_twice_is_not_found(clock: FixedClock) -> None:
    service = make_service(clock)
    reservation = service.reserve(Suv(), at(1), days=3)
    service.cancel(reservation.id)

    with pytest.raises(ReservationNotFoundError):
        service.cancel(reservation.id)


@pytest.mark.parametrize(
    "now",
    [
        pytest.param(at(1), id="at start"),
        pytest.param(at(2), id="during rental"),
        pytest.param(at(10), id="after end"),
    ],
)
def test_started_reservation_cannot_be_cancelled(clock: FixedClock, now: datetime) -> None:
    service = make_service(clock)
    reservation = service.reserve(Suv(), at(1), days=3)
    clock.set(now)

    with pytest.raises(CancellationNotAllowedError):
        service.cancel(reservation.id)


def test_reservation_can_be_cancelled_until_just_before_start(clock: FixedClock) -> None:
    repository = InMemoryReservationRepository()
    service = make_service(clock, repository=repository)
    reservation = service.reserve(Suv(), at(1), days=3)
    clock.set(at(1, hour=9, minute=59))

    service.cancel(reservation.id)

    assert repository.find_by_id(reservation.id) is None


def test_cancelling_one_type_does_not_affect_others(clock: FixedClock) -> None:
    repository = InMemoryReservationRepository()
    service = make_service(clock, fleet(sedan=1, suv=1), repository=repository)
    suv = service.reserve(Suv(), at(1), days=3)
    sedan = service.reserve(Sedan(), at(1), days=3)

    service.cancel(suv.id)

    assert repository.find_by_id(sedan.id) == sedan
    with pytest.raises(NoAvailabilityError):
        service.reserve(Sedan(), at(1), days=3)
