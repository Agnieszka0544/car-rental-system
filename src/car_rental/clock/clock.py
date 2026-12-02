from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import final, override


class Clock(ABC):
    """Source of the current time, injected so tests can control it."""

    __slots__ = ()

    @abstractmethod
    def now(self) -> datetime:
        """Current instant, timezone-aware (UTC)."""


@final
class SystemClock(Clock):
    __slots__ = ()

    @override
    def now(self) -> datetime:
        return datetime.now(UTC)
