"""Scripted demo: python -m car_rental

Fleet sizes and the turnaround gap come from factory.py, so changing them there
changes the demo too.
"""

from datetime import UTC, datetime, timedelta
from typing import Final

from car_rental import (
    DEFAULT_FLEET,
    DEFAULT_TURNAROUND_GAP,
    CarType,
    RentalError,
    RentalService,
    Reservation,
    Suv,
    create_rental_service,
)

DEMO_TYPE: Final[CarType] = Suv()


def main() -> None:
    service = create_rental_service(DEFAULT_FLEET)
    capacity = DEFAULT_FLEET.get(DEMO_TYPE, 0)
    tomorrow = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=1)

    fleet = ", ".join(f"{car_type} {count}" for car_type, count in DEFAULT_FLEET.items())
    print(f"Fleet: {fleet}. Turnaround gap: {DEFAULT_TURNAROUND_GAP}.\n")

    # One more request than there are cars, so the last one is rejected.
    booked = [
        reservation
        for attempt in range(1, capacity + 2)
        if (reservation := _try_reserve(service, f"{DEMO_TYPE} request {attempt}", tomorrow, 3))
    ]
    if not booked:
        return

    print()
    if _try_cancel(service, booked[0]):
        _try_reserve(service, f"{DEMO_TYPE} request again", tomorrow, 3)

    # All cars return at the same time and stay busy for the turnaround gap.
    returned = booked[-1].period.end
    print()
    for start in (returned, returned + DEFAULT_TURNAROUND_GAP):
        _try_reserve(service, f"{DEMO_TYPE} from {start:%H:%M} after return", start, 1)


def _try_reserve(
    service: RentalService, label: str, start: datetime, days: int
) -> Reservation | None:
    try:
        reservation = service.reserve(DEMO_TYPE, start, days)
    except RentalError as error:
        print(f"{label:<28} rejected   {type(error).__name__}: {error}")
        return None
    print(f"{label:<28} reserved   {_describe(reservation)}")
    return reservation


def _try_cancel(service: RentalService, reservation: Reservation) -> bool:
    try:
        service.cancel(reservation.id)
    except RentalError as error:
        print(f"{'Cancel':<28} failed     {type(error).__name__}: {error}")
        return False
    print(f"{'Cancelled':<28}            {_describe(reservation)}")
    return True


def _describe(reservation: Reservation) -> str:
    period = reservation.period
    return (
        f"{reservation.car_type} {period.start:%Y-%m-%d %H:%M} -> {period.end:%Y-%m-%d %H:%M} UTC"
        f" (id …{str(reservation.id)[-8:]})"  # UUIDv7 starts with a timestamp
    )


if __name__ == "__main__":
    main()
