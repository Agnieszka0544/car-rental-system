"""All errors raised by the system inherit from RentalError, so callers can catch one base class."""


class RentalError(Exception):
    """Base class for all car rental errors."""


class InvalidReservationError(RentalError):
    """The request itself is invalid (bad dates, bad length, car type not offered)."""


class NoAvailabilityError(RentalError):
    """The request is valid, but no car of the type is free for the whole period."""


class ReservationNotFoundError(RentalError):
    """No reservation with this id exists (never created or already cancelled)."""


class CancellationNotAllowedError(RentalError):
    """The reservation has already started, so it can no longer be cancelled."""


class InvalidConfigurationError(RentalError):
    """The system was composed with invalid settings (e.g. negative gap or fleet count)."""
