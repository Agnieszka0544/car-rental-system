import pytest
from support.builders import at
from support.fixed_clock import FixedClock


@pytest.fixture
def clock() -> FixedClock:
    """'Now' is day 0 at 00:00 UTC; tests book from day 1 onwards."""
    return FixedClock(at(0, hour=0))
