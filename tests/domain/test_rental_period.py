from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from support.builders import ONE_HOUR, at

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
def test_of_rejects_non_integer_days(days: Any) -> None:
    with pytest.raises(InvalidReservationError):
        RentalPeriod.of(at(1), days)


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


EXISTING = RentalPeriod(at(5), at(10))


@pytest.mark.parametrize(
    ("other", "expected"),
    [
        pytest.param(RentalPeriod(at(1), at(3)), False, id="entirely before"),
        pytest.param(RentalPeriod(at(11), at(12)), False, id="entirely after"),
        pytest.param(RentalPeriod(at(3), at(5)), False, id="touching start"),
        pytest.param(RentalPeriod(at(10), at(12)), False, id="touching end"),
        pytest.param(RentalPeriod(at(3), at(6)), True, id="overlapping start"),
        pytest.param(RentalPeriod(at(9), at(12)), True, id="overlapping end"),
        pytest.param(RentalPeriod(at(6), at(8)), True, id="contained"),
        pytest.param(RentalPeriod(at(1), at(12)), True, id="containing"),
        pytest.param(RentalPeriod(at(5), at(10)), True, id="identical"),
    ],
)
def test_overlaps_truth_table(other: RentalPeriod, expected: bool) -> None:
    assert EXISTING.overlaps(other) is expected
    assert other.overlaps(EXISTING) is expected


def test_contains_start_but_not_end() -> None:
    assert EXISTING.contains(at(5))
    assert EXISTING.contains(at(10) - timedelta(microseconds=1))
    assert not EXISTING.contains(at(10))


def test_extended_by_moves_only_the_end() -> None:
    extended = EXISTING.extended_by(ONE_HOUR)

    assert extended.start == EXISTING.start
    assert extended.end == EXISTING.end + ONE_HOUR
    assert EXISTING.end == at(10)  # original unchanged (immutable)


def test_equal_by_value() -> None:
    assert RentalPeriod.of(at(1), 2) == RentalPeriod(at(1), at(3))


def test_is_immutable() -> None:
    with pytest.raises(AttributeError):
        EXISTING.start = at(1)  # type: ignore[misc]
