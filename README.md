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
| `InvalidReservationError` | days < 1 or not an integer, naive datetime, start in the past, car type not offered |
| `NoAvailabilityError` | no car of the type is free for the whole period |
| `ReservationNotFoundError` | `cancel` with an unknown or already cancelled id |
| `CancellationNotAllowedError` | `cancel` of a reservation that has already started |
| `InvalidConfigurationError` | negative fleet count or negative turnaround gap (composition time) |

## Design

```
RentalService (reserve, cancel)
 ├── Fleet                       capacity per CarType (immutable)
 ├── AvailabilityPolicy          ← PeakConcurrencyPolicy(turnaround_gap)
 ├── ReservationRepository       ← InMemoryReservationRepository
 └── Clock                       ← SystemClock / FixedClock (tests)
Domain: CarType ← Sedan / Suv / Van, RentalPeriod, Reservation, ReservationId
```

- **Pool per car type.** A booking takes "one SUV", not a specific SUV. A physical car would be assigned at pickup (out of scope).
- **Car types are classes.** `CarType` is abstract; `Sedan`, `Suv` and `Van` are subclasses. A new type is a new subclass plus a fleet entry, and type-specific behaviour can later be added as an overridden method.
- **Value objects and entities.** `CarType`, `RentalPeriod` and `ReservationId` are immutable value objects: equal when their values are equal. `Reservation` is an entity: immutable, but equal only to a reservation with the same id.
- **Turnaround gap.** A returned car needs time before the next rental. A reservation occupies a car for `[start, end + gap)`. With a 1h gap, a car returned at 10:00 is free from 11:00, and a new rental must also end at least 1h before a later one starts. The gap is set in code in `factory.py` and is not a parameter of `reserve`.
- **Availability check: peak overlap (sweep line).** Counting reservations that overlap the request is wrong: two reservations can both overlap it without overlapping each other, and then they can share one car. The policy instead clips the overlapping occupancy windows to the requested window, turns them into `(time, +1)` / `(time, -1)` events, sorts them (a return comes before a pickup at the same instant) and finds the highest number of cars in use at any moment. The request is accepted if `peak + 1 <= capacity`. Cost: O(n) filter + O(k log k) sort for k overlapping reservations. If the peak never exceeds the fleet size, a real assignment of cars always exists (interval partitioning), so the pool model never rejects a feasible request.
- **SOLID.** Each class has one job; the service depends on abstractions (`ReservationRepository`, `AvailabilityPolicy`, `Clock`) injected in `factory.py`, the single composition root. A different rule (per-type gap, maintenance windows) is a new policy; a different store is a new repository.
- **Errors as exceptions**, all under `RentalError`, so callers can tell "bad input" from "fully booked".
- **Modern Python.** Frozen slotted dataclasses, `typing.override` / `final`, `Self`, a PEP 695 `type` alias, `uuid7`, a `py.typed` marker, `mypy --strict` and a broad `ruff` rule set (including `DTZ`, which forbids timezone-naive datetimes).

## Assumptions

- One time zone: all datetimes must be timezone-aware and are normalised to UTC.
- A "day" is 24 hours from the start time.
- A start equal to the current time is allowed; a start in the past is rejected.
- The system is operated by one person, who sends one request at a time.

## Known limitations and trade-offs

- In-memory only: no persistence, data is lost on restart.
- No physical car assignment (pool model).
- **Not thread-safe**: it relies on the single-operator assumption. Wrapping `reserve` and `cancel` in one lock is the upgrade path.
- Cancellation is a hard delete, so there is no history. Reservations that have already started cannot be cancelled.
- The turnaround gap is the same for all car types and fixed at composition time. Late returns don't extend it.
- The availability check scans all reservations of the type (O(n)). An interval tree per type, behind the same repository interface, would be the scaling path.
- Out of scope: pricing, customers, payments, pickup/return, maintenance, UI/REST.

## Tests

`tests/` mirrors `src/`:

- `domain/` — `CarType` equality, `RentalPeriod` validation and the overlap truth table, `Reservation` identity, `Fleet` validation.
- `policy/` — capacity, the case that a naive overlap count gets wrong, turnaround-gap edges (10:00 ✗, 10:59 ✗, 11:00 ✓ and the reverse direction), and a cross-check of the sweep line against a brute-force count on 200 random scenarios.
- `repository/` — contract tests run against every repository implementation.
- `service/` — requirements R1–R3 through `RentalService`, and cancellation rules.

Time is controlled with `FixedClock`; no domain objects are mocked.
