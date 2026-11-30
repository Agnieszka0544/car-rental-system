"""Contract every ReservationRepository implementation must satisfy."""

import pytest
from support.builders import at, booking

from car_rental.domain.car_type import Sedan, Suv
from car_rental.domain.reservation import ReservationId
from car_rental.repository.in_memory_repository import InMemoryReservationRepository
from car_rental.repository.reservation_repository import ReservationRepository


@pytest.fixture(params=[InMemoryReservationRepository], ids=lambda cls: cls.__name__)
def repository(request: pytest.FixtureRequest) -> ReservationRepository:
    repository_class: type[ReservationRepository] = request.param
    return repository_class()


def test_added_reservation_can_be_found_by_id(repository: ReservationRepository) -> None:
    reservation = booking(Suv(), at(1), 2)

    repository.add(reservation)

    assert repository.find_by_id(reservation.id) == reservation


def test_unknown_id_is_not_found(repository: ReservationRepository) -> None:
    assert repository.find_by_id(ReservationId.new()) is None


def test_find_by_type_returns_only_that_type(repository: ReservationRepository) -> None:
    suv = booking(Suv(), at(1), 2)
    sedan = booking(Sedan(), at(1), 2)
    repository.add(suv)
    repository.add(sedan)

    assert repository.find_by_type(Suv()) == [suv]
    assert repository.find_by_type(Sedan()) == [sedan]


def test_find_by_type_is_empty_for_type_without_reservations(
    repository: ReservationRepository,
) -> None:
    assert repository.find_by_type(Suv()) == []


def test_remove_deletes_from_both_lookups(repository: ReservationRepository) -> None:
    reservation = booking(Suv(), at(1), 2)
    repository.add(reservation)

    repository.remove(reservation.id)

    assert repository.find_by_id(reservation.id) is None
    assert repository.find_by_type(Suv()) == []


def test_remove_of_unknown_id_is_ignored(repository: ReservationRepository) -> None:
    repository.remove(ReservationId.new())


def test_adding_the_same_id_twice_fails(repository: ReservationRepository) -> None:
    reservation = booking(Suv(), at(1), 2)
    repository.add(reservation)

    with pytest.raises(ValueError, match="already stored"):
        repository.add(reservation)


def test_find_by_type_returns_a_copy(repository: ReservationRepository) -> None:
    reservation = booking(Suv(), at(1), 2)
    repository.add(reservation)

    repository.find_by_type(Suv()).clear()

    assert repository.find_by_type(Suv()) == [reservation]
