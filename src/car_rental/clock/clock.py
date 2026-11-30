from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import override


class Clock(ABC):
    """Source of the current time, injected so tests can control it."""

    @abstractmethod
    def now(self) -> datetime:
        """Current instant, timezone-aware (UTC)."""


class SystemClock(Clock):
    @override
    def now(self) -> datetime:
        return datetime.now(UTC)
