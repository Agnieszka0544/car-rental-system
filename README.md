# Car Rental System

A simulated car rental system allows users to reserve a car of a given type (Sedan, SUV or Van) at a chosen date and time (a full hour, e.g. 10:00, not 10:30) for a given number of days. Reservations can be cancelled. The number of cars of each type is limited.

## Running

Requires Python 3.14.

To create a virtual environment, run:

```bash
python3.14 -m venv .venv
```

Then choose one of the two setups below. Both give the same results.

**Option 1: install the package.** This installs `car_rental` into the virtual
environment in editable mode. It also installs the dev tools (pytest, mypy, ruff). Run:

```bash
.venv/bin/pip install -e ".[dev]"
```

Then, to run the scripted demo, run:

```bash
.venv/bin/python -m car_rental
```

**Option 2: don't install the package.** Install only the dev tools:

```bash
.venv/bin/pip install pytest mypy ruff
```

To run the scripted demo, run:

```bash
PYTHONPATH=src .venv/bin/python -m car_rental
```

**The commands below work the same with either option.**

To execute the unit tests, run:

```bash
.venv/bin/pytest
```

To run the strict type check, run:

```bash
.venv/bin/mypy src tests
```

To check linting and formatting, run:

```bash
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

## Design

- **Car types.** The system has three car types: Sedan, SUV and Van. `CarType` is an abstract class and each type is a subclass of it, so a new type is added by writing a new subclass and giving it a number of cars in `factory.py`.
- **Pool per car type.** A booking takes "one SUV", not a specific SUV. A physical car would be assigned at pickup.
- **Turnaround gap.** A returned car needs time before the next rental. A reservation occupies a car for `[start, end + gap)`. With a 1h gap, a car returned at 10:00 is free from 11:00, and a new rental must also end at least 1h before a later one starts.
- **Availability check: hourly counters.**
  - For each car type, `AvailabilityCalendar` keeps one counter per hour: the number of cars busy in that hour.
  - To reserve, it reads the highest counter (the peak) over the hours the booking occupies.
  - If `peak + 1 <= capacity`, it increments those counters; otherwise it rejects the request.
  - Cancelling decrements the same counters.
  - Starts and the gap are whole hours, so the peak is exact: two bookings that overlap the request but not each other can share one car (a naive overlap count would reject that).
  - If the peak never exceeds the fleet size, a real assignment of cars always exists.
- **Rolling one-year horizon.** The counters for each type are a ring buffer of 366 × 24 = 8784 slots (`array('H')`, about 17 KB), enough for a leap year. Hour `h` is stored at index `h mod 8784`; when the clock moves on, the slots of the hours that have passed are reset and reused. A booking, including its gap, must end within 366 days from the current hour.
- **Cost.** `reserve` and `cancel` are O(S), where S = 24 × days + gap hours, no matter how many reservations exist. The repository is a dict by id: O(1) add, find and remove.
- **Errors as exceptions**, all under `RentalError`, so callers can tell "bad input" from "fully booked".

## Assumptions

- One time zone: all datetimes must be timezone-aware and are normalised to UTC.
- A "day" is 24 hours from the start time.
- A start equal to the current time is allowed; a start in the past is rejected.
- Rentals start on a full hour (e.g. 10:00, not 10:30), because availability is counted per hour.
- Bookings, including the turnaround gap, must end at most 366 days ahead.
- A booking reserves a car type from a shared pool, not a specific car; no physical car is assigned.
- Cancellation is a hard delete, so there is no history. Reservations that have already started cannot be cancelled.
- Past reservations that were not cancelled stay stored. They do not slow down new reservations, because availability is checked with the hourly counters, not by scanning stored reservations.
- The system is single-threaded and operated by one person, who enters customers' reservations one at a time, so it is not thread-safe. It can be extended for many threads and users, for example by:
  - using a single lock shared by `reserve` and `cancel`: each call holds the lock while it runs, so only one reservation or cancellation changes the state at a time;
  - storing reservations in a database and making each reservation or cancellation one transaction.

## Known limitations and trade-offs

- In-memory only: no persistence, data is lost on restart.
- The turnaround gap is one value for all car types, set in code when the service is created.
- The system does not record actual returns, so a late return is not taken into account: the car is treated as free from the booked end time plus the gap.
- The calendar (hourly counters) and the repository are two pieces of state. The service keeps them in sync; a persistent version would need to update both in one transaction, or rebuild the counters from the stored reservations at startup.
