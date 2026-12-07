"""Wall-clock timing of one call."""

from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter


@dataclass(frozen=True)
class Timed[T]:
    """A call's return value paired with its elapsed wall-clock time."""

    value: T
    elapsed_seconds: float


def measure[T](call: Callable[[], T]) -> Timed[T]:
    """Return the call's value paired with the time it took."""
    start = perf_counter()
    value = call()
    return Timed(value=value, elapsed_seconds=perf_counter() - start)
