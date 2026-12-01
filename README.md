# Car Rental System

A simulated car rental system for the CRD Engineering Technical Assessment.

Requirements:
1. Reserve a car of a given type at a desired date and time for a given number of days.
2. There are three car types: Sedan, SUV and Van.
3. The number of cars of each type is limited.
4. Unit tests prove that 1–3 are met.

Also supported: **cancelling a reservation**.

## Running

Requires Python 3.14 (it uses `uuid.uuid7()`). There are no runtime dependencies.

```bash
python3.14 -m venv .venv
.venv/bin/pip install -e ".[dev]"

.venv/bin/pytest                 # unit tests
.venv/bin/mypy src tests         # strict type check
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/python -m car_rental   # scripted demo
```

Without installing the package, the tests still run (`pyproject.toml` puts `src` on the
path), and the demo runs with `PYTHONPATH=src .venv/bin/python -m car_rental`.

## Usage

```python
from datetime import UTC, datetime
from car_rental import Suv, create_rental_service

service = create_rental_service()  # Sedan: 3, SUV: 2, Van: 1, turnaround gap 1h
reservation = service.reserve(Suv(), datetime(2030, 5, 1, 10, tzinfo=UTC), days=3)
service.cancel(reservation.id)
```

`reserve` returns a `Reservation` or raises a subclass of `RentalError`:

| Error | When |
|---|---|
| `InvalidReservationError` | days < 1 or not an integer, naive datetime, start in the past or not on a full hour, booking (plus gap) ending more than 366 days ahead, car type not offered |
| `NoAvailabilityError` | no car of the type is free for the whole period |
| `ReservationNotFoundError` | `cancel` with an unknown or already cancelled id |
| `CancellationNotAllowedError` | `cancel` of a reservation that has already started |
| `InvalidConfigurationError` | negative fleet count, or a turnaround gap that is negative or not whole hours (composition time) |

## Design

```
RentalService (reserve, cancel)
 ├── AvailabilityCalendar        Fleet capacities + turnaround gap
 │    └── HourlySlotCounter      one ring buffer of 8784 hourly counters per CarType
 ├── ReservationRepository       ← InMemoryReservationRepository (reservations by id)
 └── Clock                       ← SystemClock / FixedClock (tests)
Domain: CarType ← Sedan / Suv / Van, RentalPeriod, Reservation, ReservationId, Fleet
```

- **Pool per car type.** A booking takes "one SUV", not a specific SUV. A physical car would be assigned at pickup (out of scope).
- **Car types are classes.** `CarType` is abstract; `Sedan`, `Suv` and `Van` are subclasses. A new type is a new subclass plus a fleet entry, and type-specific behaviour can later be added as an overridden method.
- **Value objects and entities.** `CarType`, `RentalPeriod` and `ReservationId` are immutable value objects: equal when their values are equal. `Reservation` is an entity: immutable, but equal only to a reservation with the same id.
- **Turnaround gap.** A returned car needs time before the next rental. A reservation occupies a car for `[start, end + gap)`. With a 1h gap, a car returned at 10:00 is free from 11:00, and a new rental must also end at least 1h before a later one starts. The gap is a whole number of hours, set in code in `factory.py`, and is not a parameter of `reserve`.
- **Availability check: hourly counters.** For each car type, `AvailabilityCalendar` keeps one counter per hour: the number of cars busy in that hour. To reserve, it reads the highest counter over the occupied hours; if `peak + 1 <= capacity`, it increments those counters, otherwise it rejects. Cancelling decrements them. Starts and the gap are whole hours, so this is the exact peak concurrency: two bookings that overlap the request but not each other can share one car (a naive overlap count would reject that). If the peak never exceeds the fleet size, a real assignment of cars always exists (interval partitioning).
- **Rolling one-year horizon.** The counters for each type are a ring buffer of 366 × 24 = 8784 slots (`array('H')`, about 17 KB), enough for a leap year. Hour `h` is stored at index `h mod 8784`; when the clock moves on, the slots of the hours that have passed are reset and reused. A booking, including its gap, must end within 366 days from the current hour.
- **Cost.** `reserve` and `cancel` are O(S), where S = 24 × days + gap hours, no matter how many reservations exist. The repository is a dict by id: O(1) add, find and remove.
- **SOLID, pragmatically.** Each class has one job: `HourlySlotCounter` is the data structure, `AvailabilityCalendar` the rule, the repository stores reservations for cancellation, and the service orchestrates. Abstractions exist only where there is a second implementation or test double (`ReservationRepository`, `Clock`). There is one availability algorithm, so the calendar is a concrete class (no interface with a single implementation). Everything is wired in `factory.py`, the single composition root.
- **Errors as exceptions**, all under `RentalError`, so callers can tell "bad input" from "fully booked".
- **Modern Python.** Frozen slotted dataclasses, `typing.override` / `final` / `Final`, `Self`, a PEP 695 `type` alias, `array` for compact counters, `uuid7`, a `py.typed` marker, `mypy --strict` and a broad `ruff` rule set (including `DTZ`, which forbids timezone-naive datetimes).

## Assumptions

- One time zone: all datetimes must be timezone-aware and are normalised to UTC.
- A "day" is 24 hours from the start time.
- A start equal to the current time is allowed; a start in the past is rejected.
- Rentals start on a full hour (e.g. 10:00, not 10:30), because availability is counted per hour.
- The system is operated by one person, who sends one request at a time.

## Known limitations and trade-offs

- In-memory only: no persistence, data is lost on restart.
- No physical car assignment (pool model).
- **Not thread-safe**: it relies on the single-operator assumption. Wrapping `reserve` and `cancel` in one lock is the upgrade path.
- Cancellation is a hard delete, so there is no history. Reservations that have already started cannot be cancelled.
- The turnaround gap is the same for all car types and fixed at composition time. Late returns don't extend it.
- Bookings can be made at most 366 days ahead (end plus gap), and only on full hours.
- The calendar (hourly counters) and the repository are two pieces of state. The service keeps them in sync; a persistent version would need to update both in one transaction, or rebuild the counters from the stored reservations at startup.
- Past reservations stay in the repository (memory only; they no longer affect the speed of `reserve`).
- Out of scope: pricing, customers, payments, pickup/return, maintenance, UI/REST.

## Tests

`tests/` mirrors `src/`:

- `domain/` — `CarType` equality, `RentalPeriod` validation and the overlap truth table, `Reservation` identity, `Fleet` validation.
- `availability/` — the ring buffer (wrap-around, resetting passed hours, range checks, no underflow); the calendar: capacity, the case that a naive overlap count gets wrong, turnaround-gap edges (10:00 ✗, 11:00 ✓, 10:59 invalid because it is not a full hour, and the reverse direction), the 366-day horizon, and a cross-check against a brute-force per-hour count on 200 random scenarios with cancellations.
- `repository/` — contract tests run against every repository implementation.
- `service/` — requirements R1–R3 through `RentalService`, and cancellation rules.

Time is controlled with `FixedClock`; no domain objects are mocked.
