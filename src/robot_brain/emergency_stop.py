"""Emergency stop latch for blocking robot actuation."""

from __future__ import annotations


class EmergencyStopLatch:
    def __init__(self) -> None:
        self._engaged = False

    @property
    def engaged(self) -> bool:
        return self._engaged

    def engage(self) -> None:
        self._engaged = True

    def release(self) -> None:
        self._engaged = False
