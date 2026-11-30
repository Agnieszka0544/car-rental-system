"""Readable test data: at(day, hour) instead of full datetimes."""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

from car_rental.clock.clock import Clock
from car_rental.domain.car_type import CarType, Sedan, Suv, Van
from car_rental.domain.fleet import Fleet
from car_rental.domain.rental_period import RentalPeriod
from car_rental.domain.reservation import Reservation, ReservationId
from car_rental.policy.peak_concurrency_policy import PeakConcurrencyPolicy
from car_rental.repository.in_memory_repository import InMemoryReservationRepository
from car_rental.service.rental_service import RentalService

BASE = datetime(2030, 1, 1, tzinfo=UTC)
ONE_HOUR = timedelta(hours=1)


def at(day: int, hour: int = 10, minute: int = 0) -> datetime:
    """Day `day` after the base date, at hour:minute UTC. Day 0 00:00 is 'now' in tests."""
    return BASE + timedelta(days=day, hours=hour, minutes=minute)


def booking(car_type: CarType, start: datetime, days: int) -> Reservation:
    return Reservation(ReservationId.new(), car_type, RentalPeriod.of(start, days))


def fleet(sedan: int = 2, suv: int = 2, van: int = 2) -> Mapping[CarType, int]:
    return {Sedan(): sedan, Suv(): suv, Van(): van}


def make_service(
    clock: Clock,
    capacities: Mapping[CarType, int] | None = None,
    gap: timedelta = ONE_HOUR,
    repository: InMemoryReservationRepository | None = None,
) -> RentalService:
    return RentalService(
        fleet=Fleet(capacities if capacities is not None else fleet()),
        repository=repository if repository is not None else InMemoryReservationRepository(),
        policy=PeakConcurrencyPolicy(gap),
        clock=clock,
    )
