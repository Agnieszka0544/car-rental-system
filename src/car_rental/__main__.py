"""Scripted demo: python -m car_rental"""

from datetime import UTC, datetime, timedelta

from car_rental import RentalError, Reservation, Suv, create_rental_service


def _describe(reservation: Reservation) -> str:
    period = reservation.period
    return (
        f"{reservation.car_type} {period.start:%Y-%m-%d %H:%M} -> {period.end:%Y-%m-%d %H:%M} UTC"
        f" (id …{str(reservation.id)[-8:]})"  # UUIDv7 starts with a timestamp
    )


def main() -> None:
    service = create_rental_service()  # Sedan: 3, SUV: 2, Van: 1, gap 1h
    tomorrow = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=1)

    print("Fleet: Sedan 3, SUV 2, Van 1. Turnaround gap: 1h.\n")

    booked: list[Reservation] = []
    for attempt in range(1, 4):
        try:
            reservation = service.reserve(Suv(), tomorrow, days=3)
            booked.append(reservation)
            print(f"SUV request {attempt}: reserved   {_describe(reservation)}")
        except RentalError as error:
            print(f"SUV request {attempt}: rejected   {type(error).__name__}: {error}")

    first = booked[0]
    service.cancel(first.id)
    print(f"\nCancelled                  {_describe(first)}")

    again = service.reserve(Suv(), tomorrow, days=3)
    print(f"SUV request again:     reserved   {_describe(again)}")

    returned = booked[1].period.end
    for start in (returned, returned + timedelta(hours=1)):
        try:
            reservation = service.reserve(Suv(), start, days=1)
            print(f"SUV from {start:%H:%M} after return: reserved   {_describe(reservation)}")
        except RentalError as error:
            print(f"SUV from {start:%H:%M} after return: rejected   {type(error).__name__}")


if __name__ == "__main__":
    main()
