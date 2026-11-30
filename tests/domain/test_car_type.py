from typing import override

import pytest

from car_rental.domain.car_type import CarType, Sedan, Suv, Van


@pytest.mark.parametrize("car_type_class", [Sedan, Suv, Van])
def test_instances_of_the_same_type_are_equal_and_hash_the_same(
    car_type_class: type[CarType],
) -> None:
    assert car_type_class() == car_type_class()
    assert hash(car_type_class()) == hash(car_type_class())


def test_different_types_are_not_equal() -> None:
    assert Sedan() != Suv()
    assert Suv() != Van()
    assert Sedan() != Van()


def test_is_not_equal_to_other_objects() -> None:
    assert Sedan() != "Sedan"
    assert Sedan() != None  # noqa: E711 - checks __eq__ handles any object


def test_types_can_be_used_as_dictionary_keys() -> None:
    capacities = {Sedan(): 1, Suv(): 2}

    assert capacities[Suv()] == 2
    assert Van() not in capacities


def test_abstract_car_type_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        CarType()  # type: ignore[abstract]


def test_names() -> None:
    assert [Sedan().name, Suv().name, Van().name] == ["Sedan", "SUV", "Van"]


def test_new_type_is_added_by_subclassing() -> None:
    class Convertible(CarType):
        @property
        @override
        def name(self) -> str:
            return "Convertible"

    assert Convertible() == Convertible()
    assert Convertible() != Sedan()
