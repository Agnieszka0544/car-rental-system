from array import array
from typing import Final, final

_TYPECODE: Final = "H"  # unsigned, at least 2 bytes per counter


@final
class HourlySlotCounter:
    """One counter per hour for a rolling window of `size` consecutive hours.

    Hours are absolute integers (the calendar uses hours since the Unix epoch).
    The counters live in a fixed-size ring buffer: hour `h` is stored at index
    `h % size`. The window is [origin, origin + size) and only moves forward;
    when it does, the slots of the hours that have passed are reset to zero and
    reused for future hours, so memory never grows.

    This class is only the data structure. It knows nothing about datetimes,
    car types or capacity.
    """

    MAX_COUNT: Final = 2 ** (8 * array(_TYPECODE).itemsize) - 1

    __slots__ = ("_counts", "_origin", "_size")

    def __init__(self, size: int, origin: int = 0) -> None:
        if size < 1:
            raise ValueError(f"Size must be at least 1, got {size}")
        self._size = size
        self._origin = origin
        self._counts = self._zeros(size)

    @property
    def size(self) -> int:
        return self._size

    @property
    def origin(self) -> int:
        """The first hour of the window."""
        return self._origin

    def advance_to(self, hour: int) -> None:
        """Move the window so that it starts at `hour`, resetting the hours that passed.

        Moving backwards is ignored: hours that have been reset cannot come back.
        """
        passed = hour - self._origin
        if passed <= 0:
            return
        if passed >= self._size:
            self._counts = self._zeros(self._size)
        else:
            for first, last in self._segments(self._origin, hour):
                self._counts[first:last] = self._zeros(last - first)
        self._origin = hour

    def peak(self, start: int, end: int) -> int:
        """The highest counter among the hours [start, end)."""
        self._check_range(start, end)
        return max(max(self._counts[first:last]) for first, last in self._segments(start, end))

    def increment(self, start: int, end: int) -> None:
        """Add 1 to every hour in [start, end)."""
        self._check_range(start, end)
        for first, last in self._segments(start, end):
            for index in range(first, last):
                self._counts[index] += 1

    def decrement(self, start: int, end: int) -> None:
        """Subtract 1 from every hour in [start, end); all or nothing.

        Raises RuntimeError if any of the counters is already 0, which can only
        happen if a release does not match an earlier increment.
        """
        self._check_range(start, end)
        segments = self._segments(start, end)
        if any(min(self._counts[first:last]) == 0 for first, last in segments):
            raise RuntimeError(f"Counter for hours [{start}, {end}) would drop below zero")
        for first, last in segments:
            for index in range(first, last):
                self._counts[index] -= 1

    def _check_range(self, start: int, end: int) -> None:
        window_end = self._origin + self._size
        if not self._origin <= start < end <= window_end:
            raise ValueError(
                f"Hours [{start}, {end}) are not a non-empty range inside the window "
                f"[{self._origin}, {window_end})"
            )

    def _segments(self, start: int, end: int) -> tuple[tuple[int, int], ...]:
        """Index ranges covering hours [start, end): one, or two if the range wraps around."""
        first = start % self._size
        last = first + (end - start)
        if last <= self._size:
            return ((first, last),)
        return ((first, self._size), (0, last - self._size))

    @staticmethod
    def _zeros(length: int) -> array[int]:
        return array(_TYPECODE, [0]) * length
