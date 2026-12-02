"""Composition root: the single place where the system is configured in code."""

from datetime import timedelta
from types import MappingProxyType
from typing import Final

from car_rental.availability.availability_calendar import AvailabilityCalendar
from car_rental.clock.clock import Clock, SystemClock
from car_rental.domain.car_type import Sedan, Suv, Van
from car_rental.domain.fleet import Capacities, Fleet
from car_rental.repository.in_memory_repository import InMemoryReservationRepository
from car_rental.service.rental_service import RentalService

# Time a returned car needs (cleaning, inspection) before it can be rented again.
# Whole hours only (the calendar counts per hour). A code-level setting only: it
# is deliberately not a parameter of reserve() or of create_rental_service(), so
# end users cannot change it.
DEFAULT_TURNAROUND_GAP: Final = timedelta(hours=1)

DEFAULT_FLEET: Final[Capacities] = MappingProxyType({Sedan(): 3, Suv(): 2, Van(): 1})


def create_rental_service(
    capacities: Capacities = DEFAULT_FLEET,
    clock: Clock | None = None,
) -> RentalService:
    return RentalService(
        repository=InMemoryReservationRepository(),
        calendar=AvailabilityCalendar(Fleet(capacities), DEFAULT_TURNAROUND_GAP),
        clock=clock if clock is not None else SystemClock(),
    )
