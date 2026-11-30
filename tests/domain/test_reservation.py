from support.builders import at, booking

from car_rental.domain.car_type import Sedan, Suv
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation, ReservationId


def test_ids_are_unique() -> None:
    assert ReservationId.new() != ReservationId.new()


def test_ids_are_equal_by_value() -> None:
    original = ReservationId.new()

    assert ReservationId(original.value) == original


def test_reservations_with_the_same_id_are_the_same_reservation() -> None:
    reservation_id = ReservationId.new()
    first = Reservation(reservation_id, Suv(), RentalPeriod.of(at(1), 2))
    second = Reservation(reservation_id, Sedan(), RentalPeriod.of(at(5), 1))

    assert first == second
    assert hash(first) == hash(second)


def test_reservations_with_the_same_data_but_different_ids_differ() -> None:
    assert booking(Suv(), at(1), 2) != booking(Suv(), at(1), 2)
