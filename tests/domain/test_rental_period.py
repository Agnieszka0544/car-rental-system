from datetime import datetime, timedelta, timezone

import pytest
from support.builders import at

from car_rental.domain.errors import InvalidReservationError
from car_rental.domain.rental_period import RentalPeriod


@pytest.mark.parametrize("days", [1, 3, 30])
def test_of_builds_period_of_whole_days(days: int) -> None:
    period = RentalPeriod.of(at(1), days)

    assert period.start == at(1)
    assert period.end == at(1 + days)
    assert period.end - period.start == timedelta(hours=24 * days)


@pytest.mark.parametrize("days", [0, -1])
def test_of_rejects_non_positive_days(days: int) -> None:
    with pytest.raises(InvalidReservationError):
        RentalPeriod.of(at(1), days)


@pytest.mark.parametrize("days", [True, 1.5, "2", None])
def test_of_rejects_non_integer_days(days: object) -> None:
    with pytest.raises(InvalidReservationError):
        RentalPeriod.of(at(1), days)  # type: ignore[arg-type]


def test_rejects_naive_datetime() -> None:
    with pytest.raises(InvalidReservationError):
        RentalPeriod.of(datetime(2030, 1, 2, 10), 1)  # noqa: DTZ001 - naive on purpose


@pytest.mark.parametrize(("start", "end"), [(at(2), at(2)), (at(3), at(2))])
def test_rejects_start_not_before_end(start: datetime, end: datetime) -> None:
    with pytest.raises(InvalidReservationError):
        RentalPeriod(start, end)


def test_normalises_other_time_zones_to_utc() -> None:
    warsaw_winter = timezone(timedelta(hours=1))
    period = RentalPeriod.of(datetime(2030, 1, 2, 11, tzinfo=warsaw_winter), 1)

    assert period.start == at(1)
    assert period.start.utcoffset() == timedelta(0)


def test_equal_by_value() -> None:
    assert RentalPeriod.of(at(1), 2) == RentalPeriod(at(1), at(3))


def test_is_immutable() -> None:
    with pytest.raises(AttributeError):
        RentalPeriod(at(5), at(10)).start = at(1)  # type: ignore[misc]
