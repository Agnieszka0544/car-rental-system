"""Composition root: the single place where the system is configured in code."""

from collections.abc import Mapping
from datetime import timedelta
from types import MappingProxyType

from car_rental.clock.clock import Clock, SystemClock
from car_rental.domain.car_type import CarType, Sedan, Suv, Van
from car_rental.domain.fleet import Fleet
from car_rental.policy.peak_concurrency_policy import PeakConcurrencyPolicy
from car_rental.repository.in_memory_repository import InMemoryReservationRepository
from car_rental.service.rental_service import RentalService

# Time a returned car needs (cleaning, inspection) before it can be rented again.
# A code-level setting only: it is deliberately not a parameter of reserve() or
# of create_rental_service(), so end users cannot change it.
DEFAULT_TURNAROUND_GAP = timedelta(hours=1)

DEFAULT_FLEET: Mapping[CarType, int] = MappingProxyType({Sedan(): 3, Suv(): 2, Van(): 1})


def create_rental_service(
    capacities: Mapping[CarType, int] = DEFAULT_FLEET,
    clock: Clock | None = None,
) -> RentalService:
    return RentalService(
        fleet=Fleet(capacities),
        repository=InMemoryReservationRepository(),
        policy=PeakConcurrencyPolicy(DEFAULT_TURNAROUND_GAP),
        clock=clock if clock is not None else SystemClock(),
    )
