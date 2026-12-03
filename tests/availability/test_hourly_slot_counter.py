import pytest

from car_rental.availability.hourly_slot_counter import HourlySlotCounter


def test_size_must_be_positive() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        HourlySlotCounter(0)


def test_counters_hold_at_least_16_bits() -> None:
    assert HourlySlotCounter.MAX_COUNT >= 2**16 - 1


def test_new_counter_is_empty() -> None:
    counter = HourlySlotCounter(10)

    assert counter.peak(0, 10) == 0


def test_increment_raises_only_the_given_hours() -> None:
    counter = HourlySlotCounter(10)

    counter.increment(2, 5)

    assert counter.peak(2, 5) == 1
    assert counter.peak(0, 2) == 0
    assert counter.peak(5, 10) == 0


def test_peak_is_the_highest_counter_in_the_range() -> None:
    counter = HourlySlotCounter(10)
    counter.increment(1, 4)
    counter.increment(3, 6)  # hour 3 is counted twice

    assert counter.peak(0, 10) == 2
    assert counter.peak(4, 6) == 1


def test_decrement_undoes_increment() -> None:
    counter = HourlySlotCounter(10)
    counter.increment(2, 5)

    counter.decrement(2, 5)

    assert counter.peak(0, 10) == 0


def test_range_that_wraps_past_the_end_of_the_buffer() -> None:
    counter = HourlySlotCounter(10)
    counter.advance_to(5)

    counter.increment(8, 13)  # indexes 8, 9, 0, 1, 2

    assert counter.peak(8, 13) == 1
    assert counter.peak(12, 13) == 1
    assert counter.peak(13, 15) == 0
    assert counter.peak(5, 8) == 0


def test_advance_resets_the_hours_that_passed_and_reuses_their_slots() -> None:
    counter = HourlySlotCounter(10)
    counter.increment(0, 3)

    counter.advance_to(2)

    assert counter.peak(2, 3) == 1
    assert counter.peak(10, 12) == 0  # hours 10 and 11 reuse the slots of hours 0 and 1


def test_advancing_by_more_than_the_size_resets_everything() -> None:
    counter = HourlySlotCounter(10)
    counter.increment(0, 10)

    counter.advance_to(25)

    assert counter.peak(25, 35) == 0


@pytest.mark.parametrize(
    ("start", "end"),
    [
        pytest.param(4, 6, id="starts before the window"),
        pytest.param(10, 16, id="ends after the window"),
        pytest.param(7, 7, id="empty range"),
        pytest.param(8, 7, id="reversed range"),
    ],
)
def test_range_outside_the_window_is_rejected(start: int, end: int) -> None:
    counter = HourlySlotCounter(10)
    counter.advance_to(5)  # window [5, 15)

    with pytest.raises(ValueError, match="inside the window"):
        counter.peak(start, end)
    with pytest.raises(ValueError, match="inside the window"):
        counter.increment(start, end)
    with pytest.raises(ValueError, match="inside the window"):
        counter.decrement(start, end)


def test_decrement_below_zero_fails_and_changes_nothing() -> None:
    counter = HourlySlotCounter(10)
    counter.increment(0, 2)

    with pytest.raises(RuntimeError, match="below zero"):
        counter.decrement(0, 3)

    assert counter.peak(0, 2) == 1


def test_decrement_below_zero_in_the_wrapped_part_fails_and_changes_nothing() -> None:
    counter = HourlySlotCounter(10)
    counter.advance_to(5)
    counter.increment(8, 12)  # indexes 8, 9, 0, 1

    with pytest.raises(RuntimeError, match="below zero"):
        counter.decrement(8, 13)  # index 2 (hour 12) is 0

    assert counter.peak(8, 12) == 1
