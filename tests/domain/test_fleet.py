import pytest

from car_rental.domain.car_type import CarType, Sedan, Suv, Van
from car_rental.domain.errors import InvalidConfigurationError, InvalidReservationError
from car_rental.domain.fleet import Fleet


def test_reports_capacity_per_type() -> None:
    fleet = Fleet({Sedan(): 3, Suv(): 2, Van(): 1})

    assert fleet.capacity_of(Sedan()) == 3
    assert fleet.capacity_of(Suv()) == 2
    assert fleet.capacity_of(Van()) == 1


@pytest.mark.parametrize("count", [-1, 1.5, True, "2"])
def test_rejects_invalid_counts(count: object) -> None:
    with pytest.raises(InvalidConfigurationError):
        Fleet({Sedan(): count})  # type: ignore[dict-item]


@pytest.mark.parametrize(
    "capacities",
    [
        pytest.param([(Sedan(), 1)], id="list of pairs"),
        pytest.param(None, id="None"),
        pytest.param(3, id="int"),
    ],
)
def test_rejects_capacities_that_are_not_a_mapping(capacities: object) -> None:
    with pytest.raises(InvalidConfigurationError, match="must be a Mapping"):
        Fleet(capacities)  # type: ignore[arg-type]


def test_rejects_keys_that_are_not_car_types() -> None:
    with pytest.raises(InvalidConfigurationError):
        Fleet({"Sedan": 1})  # type: ignore[dict-item]


def test_zero_is_allowed_and_offered() -> None:
    fleet = Fleet({Van(): 0})

    assert fleet.offers(Van())
    assert fleet.capacity_of(Van()) == 0


def test_type_without_entry_is_not_offered() -> None:
    fleet = Fleet({Sedan(): 1})

    assert not fleet.offers(Van())
    with pytest.raises(InvalidReservationError):
        fleet.capacity_of(Van())


def test_changing_the_input_after_construction_has_no_effect() -> None:
    capacities: dict[CarType, int] = {Sedan(): 1}
    fleet = Fleet(capacities)

    capacities[Sedan()] = 99
    capacities[Van()] = 5

    assert fleet.capacity_of(Sedan()) == 1
    assert not fleet.offers(Van())


def test_repr_lists_capacities() -> None:
    assert repr(Fleet({Sedan(): 3, Van(): 1})) == "Fleet({Sedan: 3, Van: 1})"
