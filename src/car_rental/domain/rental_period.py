from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Self

from car_rental.domain.errors import InvalidReservationError


@dataclass(frozen=True, slots=True)
class RentalPeriod:
    """The time a customer books a car for: a half-open interval [start, end) in UTC.

    Value object. Holds only what the customer booked; operational buffers such
    as the turnaround gap are applied by the availability policy, not stored here.
    """

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        _require_timezone_aware(self.start, "start")
        _require_timezone_aware(self.end, "end")
        if self.start >= self.end:
            raise InvalidReservationError(
                f"Period start {self.start} must be before its end {self.end}"
            )
        # Normalise to UTC: one time zone everywhere, no DST in arithmetic.
        object.__setattr__(self, "start", self.start.astimezone(UTC))
        object.__setattr__(self, "end", self.end.astimezone(UTC))

    @classmethod
    def of(cls, start: datetime, days: int) -> Self:
        """Build a period of `days` whole days (24h each) starting at `start`."""
        if isinstance(days, bool) or not isinstance(days, int):
            raise InvalidReservationError(f"Number of days must be an integer, got {days!r}")
        if days < 1:
            raise InvalidReservationError(f"Number of days must be at least 1, got {days}")
        _require_timezone_aware(start, "start")
        return cls(start, start + timedelta(days=days))

    def overlaps(self, other: RentalPeriod) -> bool:
        """True if the periods share at least one instant (touching ends do not overlap)."""
        return self.start < other.end and other.start < self.end

    def contains(self, instant: datetime) -> bool:
        return self.start <= instant < self.end

    def extended_by(self, gap: timedelta) -> RentalPeriod:
        """Return a period with the end moved later by `gap` (used for occupancy)."""
        return RentalPeriod(self.start, self.end + gap)


def _require_timezone_aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime):
        raise InvalidReservationError(f"{field} must be a datetime, got {value!r}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidReservationError(f"{field} must be timezone-aware, got naive {value}")
