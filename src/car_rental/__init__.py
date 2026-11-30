"""Simulated car rental system."""

from car_rental.clock import Clock, SystemClock
from car_rental.domain import (
    CancellationNotAllowedError,
    Capacities,
    CarType,
    Fleet,
    InvalidConfigurationError,
    InvalidReservationError,
    NoAvailabilityError,
    RentalError,
    RentalPeriod,
    Reservation,
    ReservationId,
    ReservationNotFoundError,
    Sedan,
    Suv,
    Van,
)
from car_rental.factory import DEFAULT_FLEET, DEFAULT_TURNAROUND_GAP, create_rental_service
from car_rental.policy import AvailabilityPolicy, PeakConcurrencyPolicy
from car_rental.repository import InMemoryReservationRepository, ReservationRepository
from car_rental.service import RentalService

__all__ = [
    "DEFAULT_FLEET",
    "DEFAULT_TURNAROUND_GAP",
    "AvailabilityPolicy",
    "CancellationNotAllowedError",
    "Capacities",
    "CarType",
    "Clock",
    "Fleet",
    "InMemoryReservationRepository",
    "InvalidConfigurationError",
    "InvalidReservationError",
    "NoAvailabilityError",
    "PeakConcurrencyPolicy",
    "RentalError",
    "RentalPeriod",
    "RentalService",
    "Reservation",
    "ReservationId",
    "ReservationNotFoundError",
    "ReservationRepository",
    "Sedan",
    "Suv",
    "SystemClock",
    "Van",
    "create_rental_service",
]
