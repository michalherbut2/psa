"""Shape and behaviour of the timing helper."""

import dataclasses

import pytest

from binpack.shared.timing import Timed, measure


def test_timed_declares_fields() -> None:
    timed = Timed(value=1, elapsed_seconds=0.5)

    assert [field.name for field in dataclasses.fields(timed)] == ["value", "elapsed_seconds"]


def test_timed_is_frozen() -> None:
    timed = Timed(value=1, elapsed_seconds=0.5)

    with pytest.raises(dataclasses.FrozenInstanceError):
        timed.value = 2


def test_measure_pairs_the_value_with_elapsed_seconds() -> None:
    sentinel = object()

    timed = measure(lambda: sentinel)

    assert timed.value is sentinel
    assert isinstance(timed.elapsed_seconds, float)
    assert timed.elapsed_seconds >= 0.0


def test_measure_propagates_the_exception() -> None:
    error = RuntimeError("boom")

    def raise_error() -> int:
        raise error

    with pytest.raises(RuntimeError) as excinfo:
        measure(raise_error)

    assert excinfo.value is error


def test_measure_reports_the_clock_delta(monkeypatch: pytest.MonkeyPatch) -> None:
    readings = iter([10.0, 10.25])
    monkeypatch.setattr("binpack.shared.timing.perf_counter", lambda: next(readings))

    timed = measure(lambda: "value")

    assert timed.value == "value"
    assert timed.elapsed_seconds == 0.25
